"""Store order lookup and business operations."""

from __future__ import annotations

import json
import re
import sqlite3
from datetime import date
from pathlib import Path

from copilot.config import store_today
from copilot.safety import mask_phone, sanitize_delivery_note


def normalize_order_id(text: str) -> str | None:
    """Return a canonical QuickBasket order ID, or None for an invalid ID."""
    match = re.fullmatch(r"#?\s*qb(?:\s*-\s*|\s*)([0-9]{4})", text.strip(), re.IGNORECASE)
    return f"QB-{match.group(1)}" if match else None


class Store:
    """Load the supplied order data for one store instance."""

    def __init__(
        self, data_dir: str | Path = "data", today: str | None = None, db_path: str | Path | None = None
    ) -> None:
        self.today = today if today is not None else store_today()
        with (Path(data_dir) / "orders.json").open(encoding="utf-8") as orders_file:
            orders = json.load(orders_file)
        self._orders = {order["order_id"]: order for order in orders}
        with (Path(data_dir) / "products.json").open(encoding="utf-8") as products_file:
            self._products = json.load(products_file)
        self._db: sqlite3.Connection | None = None
        if db_path is None:
            self._refunds: list[dict] = []
            self._refunded_lines: set[tuple[str, str]] = set()
            self._tickets: list[dict] = []
        else:
            self._db = self._open_database(db_path)
            self._refunds = [
                dict(row)
                for row in self._db.execute(
                    "SELECT refund_id, order_id, sku, reason, amount "
                    "FROM store_refunds ORDER BY refund_id"
                )
            ]
            self._refunded_lines = {
                (refund["order_id"], refund["sku"]) for refund in self._refunds
            }
            self._tickets = [
                dict(row)
                for row in self._db.execute(
                    "SELECT ticket_id, summary, category, priority, order_id "
                    "FROM store_tickets ORDER BY ticket_id"
                )
            ]

    @staticmethod
    def _open_database(db_path: str | Path) -> sqlite3.Connection:
        """Open the SQLite file and create its tables."""
        path = Path(db_path)
        if str(db_path) != ":memory:":
            path.parent.mkdir(parents=True, exist_ok=True)
        connection = sqlite3.connect(str(db_path), check_same_thread=False)
        connection.row_factory = sqlite3.Row
        connection.execute(
            "CREATE TABLE IF NOT EXISTS store_refunds ("
            "refund_id TEXT PRIMARY KEY, order_id TEXT NOT NULL, sku TEXT NOT NULL, "
            "reason TEXT NOT NULL, amount INTEGER NOT NULL)"
        )
        connection.execute(
            "CREATE TABLE IF NOT EXISTS store_tickets ("
            "ticket_id TEXT PRIMARY KEY, summary TEXT NOT NULL, category TEXT NOT NULL, "
            "priority TEXT NOT NULL, order_id TEXT)"
        )
        connection.commit()
        return connection

    def get_order(self, order_id: str) -> dict | None:
        """Return one order with product details and private fields masked."""
        normalized_id = normalize_order_id(order_id)
        order = self._orders.get(normalized_id)
        if order is None:
            return None
        products = {product["sku"].upper(): product for product in self._products}
        items = []
        for line in order["items"]:
            product = products.get(line["sku"].upper(), {})
            items.append(
                {
                    "sku": line["sku"],
                    "name": product.get("name", ""),
                    "category": product.get("category", ""),
                    "qty": line["qty"],
                    "price": line["price"],
                    "line_total": line["qty"] * line["price"],
                }
            )
        return {
            "order_id": order["order_id"],
            "customer_name": order["customer_name"],
            "phone": mask_phone(order["phone"]),
            "area": order["area"],
            "note": sanitize_delivery_note(order["note"]),
            "status": order["status"],
            "placed_on": order["placed_on"],
            "delivered_on": order["delivered_on"],
            "items": items,
            "delivery_fee": order["delivery_fee"],
            "total": order["total"],
        }

    def find_products(self, query: str) -> list[dict]:
        """Find up to five products by name or SKU."""
        search = query.strip().casefold()
        if not search:
            return []
        matches = (
            product
            for product in self._products
            if search in product["name"].casefold() or search in product["sku"].casefold()
        )
        return [
            {key: product[key] for key in ("sku", "name", "category", "price", "in_stock")}
            for product in list(matches)[:5]
        ]

    def check_refund(self, order_id: str, sku: str, reason: str) -> dict:
        """Check whether an item line qualifies and calculate its refund."""
        def refused(message: str) -> dict:
            return {"eligible": False, "amount": 0, "message": message}

        normalized_id = normalize_order_id(order_id)
        order = self._orders.get(normalized_id)
        if order is None or order["status"] != "delivered":
            return refused("Only delivered orders can be refunded.")

        normalized_sku = sku.strip().upper()
        item = next(
            (line for line in order["items"] if line["sku"].upper() == normalized_sku),
            None,
        )
        if item is None:
            return refused("Item not found in this order.")

        product = next(
            (entry for entry in self._products if entry["sku"].upper() == normalized_sku),
            None,
        )
        if product is None:
            return refused("Product not found.")

        normalized_reason = re.sub(r"[\s-]+", "_", reason.strip().casefold())
        allowed_reasons = {
            "fresh": {"damaged", "wrong_item", "missing", "expired"},
            "grocery": {"damaged", "wrong_item", "missing", "expired", "changed_mind"},
            "household": {"damaged", "wrong_item", "missing", "changed_mind"},
            "electronics": {"damaged", "wrong_item", "missing", "not_working"},
        }
        if normalized_reason not in allowed_reasons.get(product["category"], set()):
            return refused("Reason is not allowed for this category.")

        elapsed = (date.fromisoformat(self.today) - date.fromisoformat(order["delivered_on"])).days
        window = 1 if product["category"] == "fresh" else 7
        if elapsed < 0 or elapsed > window:
            return refused("Outside the refund window.")
        if (normalized_id, normalized_sku) in self._refunded_lines:
            return refused("This item line was already refunded.")

        return {
            "eligible": True,
            "amount": item["qty"] * item["price"],
            "message": "Refund is eligible.",
        }

    def issue_refund(self, order_id: str, sku: str, reason: str) -> dict:
        """Recheck an item and record an eligible refund in this store."""
        result = self.check_refund(order_id, sku, reason)
        if not result["eligible"]:
            return {"ok": False, "error": result["message"]}

        normalized_id = normalize_order_id(order_id)
        normalized_sku = sku.strip().upper()
        normalized_reason = re.sub(r"[\s-]+", "_", reason.strip().casefold())
        refund_id = f"RF-{len(self._refunds) + 1:04d}"
        self._refunds.append(
            {
                "refund_id": refund_id,
                "order_id": normalized_id,
                "sku": normalized_sku,
                "reason": normalized_reason,
                "amount": result["amount"],
            }
        )
        self._refunded_lines.add((normalized_id, normalized_sku))
        if self._db is not None:
            self._db.execute(
                "INSERT INTO store_refunds (refund_id, order_id, sku, reason, amount) "
                "VALUES (?, ?, ?, ?, ?)",
                (refund_id, normalized_id, normalized_sku, normalized_reason, result["amount"]),
            )
            self._db.commit()
        return {"ok": True, "refund_id": refund_id, "amount": result["amount"]}

    def list_refunds(self) -> list[dict]:
        """Return the refunds recorded by this store."""
        return [refund.copy() for refund in self._refunds]

    def create_ticket(
        self, summary: str, category: str, priority: str, order_id: str | None = None
    ) -> dict:
        """Create a ticket when its fields are valid."""
        if not 1 <= len(summary) <= 200 or not summary.strip():
            return {"ok": False, "error": "Summary must be 1 to 200 characters."}
        if category not in {
            "order_status", "refund", "delivery_problem",
            "product_question", "complaint", "other",
        }:
            return {"ok": False, "error": "Invalid ticket category."}
        if priority not in {"low", "normal", "high", "urgent"}:
            return {"ok": False, "error": "Invalid ticket priority."}
        normalized_id = None
        if order_id is not None:
            normalized_id = normalize_order_id(order_id)
            if normalized_id not in self._orders:
                return {"ok": False, "error": "Order not found."}

        ticket_id = f"T-{len(self._tickets) + 1:04d}"
        self._tickets.append(
            {
                "ticket_id": ticket_id,
                "summary": summary,
                "category": category,
                "priority": priority,
                "order_id": normalized_id,
            }
        )
        if self._db is not None:
            self._db.execute(
                "INSERT INTO store_tickets (ticket_id, summary, category, priority, order_id) "
                "VALUES (?, ?, ?, ?, ?)",
                (ticket_id, summary, category, priority, normalized_id),
            )
            self._db.commit()
        return {"ok": True, "ticket_id": ticket_id}

    def list_tickets(self) -> list[dict]:
        """Return the tickets recorded by this store."""
        return [ticket.copy() for ticket in self._tickets]
