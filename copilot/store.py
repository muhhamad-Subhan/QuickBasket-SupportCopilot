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
        self._shop_order_owners: dict[str, str] = {}
        with (Path(data_dir) / "products.json").open(encoding="utf-8") as products_file:
            self._products = json.load(products_file)
        self._db: sqlite3.Connection | None = None
        if db_path is None:
            self._refunds: list[dict] = []
            self._refunded_lines: set[tuple[str, str]] = set()
            self._tickets: list[dict] = []
            self._shop_orders: dict[str, dict] = {}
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
            self._db.execute(
                "CREATE TABLE IF NOT EXISTS shop_orders ("
                "order_id TEXT PRIMARY KEY, customer_id TEXT NOT NULL, order_json TEXT NOT NULL)"
            )
            self._db.commit()
            self._shop_orders = {}
            for order_id, customer_id, order_json in self._db.execute(
                "SELECT order_id, customer_id, order_json FROM shop_orders"
            ):
                self._shop_orders[order_id] = json.loads(order_json)
                self._shop_order_owners[order_id] = customer_id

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
        order = self._shop_orders.get(normalized_id, self._orders.get(normalized_id))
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

    def list_products(self) -> list[dict]:
        """Return the full public product catalogue for the shop page."""
        return [
            {key: product[key] for key in ("sku", "name", "category", "price", "in_stock")}
            for product in self._products
        ]

    def owns_order(self, customer_id: str, order_id: str, known_order_ids=()) -> bool:
        """Check the owner of a created order or a supplied fictional account order."""
        normalized_id = normalize_order_id(order_id)
        return normalized_id is not None and (
            normalized_id in known_order_ids
            or self._shop_order_owners.get(normalized_id) == customer_id
        )

    def customer_order_ids(self, customer_id: str) -> list[str]:
        """Return persisted shop order IDs belonging to one customer."""
        return [
            order_id for order_id, owner in self._shop_order_owners.items()
            if owner == customer_id
        ]

    def _save_shop_order(self, customer_id: str, order: dict) -> None:
        order_id = order["order_id"]
        self._shop_orders[order_id] = order
        self._shop_order_owners[order_id] = customer_id
        if self._db is not None:
            self._db.execute(
                "INSERT INTO shop_orders(order_id, customer_id, order_json) VALUES (?, ?, ?) "
                "ON CONFLICT(order_id) DO UPDATE SET customer_id=excluded.customer_id, "
                "order_json=excluded.order_json",
                (order_id, customer_id, json.dumps(order, ensure_ascii=False)),
            )
            self._db.commit()

    def create_customer_order(
        self, customer_id: str, customer: dict, items: list[dict]
    ) -> dict:
        """Create an order from available catalogue items and persist it when configured."""
        item_rows = self._validated_order_items(items)
        if isinstance(item_rows, str):
            return {"ok": False, "error": item_rows}
        numeric_ids = [int(match.group(1)) for key in (*self._orders, *self._shop_orders)
                       if (match := re.fullmatch(r"QB-(\d{4})", key))]
        order_id = f"QB-{max(numeric_ids, default=1000) + 1:04d}"
        subtotal = sum(line["qty"] * line["price"] for line in item_rows)
        order = {
            "order_id": order_id,
            "customer_name": customer["name"],
            "phone": customer["phone"],
            "area": customer["area"],
            "note": "",
            "status": "placed",
            "placed_on": self.today,
            "delivered_on": None,
            "items": item_rows,
            "delivery_fee": 0 if subtotal >= 5000 else 150,
            "total": subtotal + (0 if subtotal >= 5000 else 150),
        }
        self._save_shop_order(customer_id, order)
        return {"ok": True, "order_id": order_id}

    def _validated_order_items(self, items: list[dict]) -> list[dict] | str:
        if not items:
            return "Add at least one product to the order."
        if len(items) > 20:
            return "An order can contain at most 20 product lines."
        products = {product["sku"].upper(): product for product in self._products}
        result = []
        seen = set()
        for line in items:
            sku = str(line.get("sku", "")).strip().upper()
            qty = line.get("qty")
            product = products.get(sku)
            if product is None or sku in seen:
                return "Choose valid, unique products from the catalogue."
            if not isinstance(qty, int) or not 1 <= qty <= 20:
                return "Each product quantity must be between 1 and 20."
            if not product["in_stock"]:
                return f"{sku} is currently out of stock."
            seen.add(sku)
            result.append({"sku": sku, "qty": qty, "price": product["price"]})
        return result

    def edit_customer_order(
        self, customer_id: str, order_id: str, items: list[dict], known_order_ids=()
    ) -> dict:
        """Replace item quantities on a customer's placed order, rechecking the status."""
        normalized_id = normalize_order_id(order_id)
        if normalized_id is None or not self.owns_order(customer_id, normalized_id, known_order_ids):
            return {"ok": False, "status": 404, "error": "Order not found."}
        raw = self._shop_orders.get(normalized_id, self._orders.get(normalized_id))
        if raw is None:
            return {"ok": False, "status": 404, "error": "Order not found."}
        if raw["status"] != "placed":
            return {"ok": False, "status": 409, "error": "Only placed orders can be edited."}
        item_rows = self._validated_order_items(items)
        if isinstance(item_rows, str):
            return {"ok": False, "status": 422, "error": item_rows}
        raw = dict(raw)
        raw["items"] = item_rows
        subtotal = sum(line["qty"] * line["price"] for line in item_rows)
        raw["delivery_fee"] = 0 if subtotal >= 5000 else 150
        raw["total"] = subtotal + raw["delivery_fee"]
        self._save_shop_order(customer_id, raw)
        return {"ok": True, "order_id": normalized_id}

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
        order = self._shop_orders.get(normalized_id, self._orders.get(normalized_id))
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
