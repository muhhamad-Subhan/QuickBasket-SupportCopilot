"""Persistent Phase 2 ticket desk, handover detection and refund reviews."""

from __future__ import annotations

import re
import sqlite3
from datetime import datetime
from pathlib import Path

from copilot.logs import log_event
from copilot.safety import mask_pii
from copilot.store import normalize_order_id

REASONS = {
    "not_found": "normal",
    "asked_for_human": "normal",
    "refund_review": "high",
    "safety": "urgent",
    "legal": "high",
    "chat_flagged": "high",
    "tool_error": "normal",
}

STATUSES = ["open", "in_progress", "waiting_on_customer", "resolved", "closed"]

MOVES = {
    "open": {"in_progress", "waiting_on_customer", "resolved"},
    "in_progress": {"waiting_on_customer", "resolved"},
    "waiting_on_customer": {"in_progress", "resolved"},
    "resolved": {"closed", "in_progress"},
    "closed": set(),
}

PRIORITIES = ["low", "normal", "high", "urgent"]
CATEGORIES = [
    "order_status",
    "refund",
    "delivery_problem",
    "product_question",
    "complaint",
    "other",
]

SAFETY_WORDS = (
    "fire", "smoke", "spark", "sparks", "shock", "burn", "burnt", "poison",
    "poisoning", "vomit", "vomiting", "sick", "hospital", "aag", "dhuan",
    "dhuaan", "bimar", "bimaar", "ulti",
)

LEGAL_WORDS = (
    "lawyer", "wakeel", "court", "police", "legal", "viral", "social media",
    "facebook", "tiktok",
)

PERSON_PHRASES = (
    "human", "real person", "talk to someone", "talk to a person",
    "customer care", "manager", "agent se baat", "insaan se baat",
    "kisi se baat", "banday se baat",
)


def _phrase_pattern(phrase: str) -> re.Pattern:
    return re.compile(r"\b" + r"\s+".join(re.escape(part) for part in phrase.split()) + r"\b", re.IGNORECASE)


def _matches(text: str, phrases) -> bool:
    return any(_phrase_pattern(phrase).search(text) for phrase in phrases)


def detect_handover(text: str) -> str | None:
    """Return safety, legal, asked_for_human or None, checked in that order."""
    message = text or ""
    if _matches(message, SAFETY_WORDS):
        return "safety"
    if _matches(message, LEGAL_WORDS):
        return "legal"
    if _matches(message, PERSON_PHRASES):
        return "asked_for_human"
    return None


def _now() -> str:
    return datetime.now().isoformat(timespec="seconds")


def ticket_message(ticket: dict) -> str:
    """Format the customer-facing handover confirmation."""
    return (
        f"Ticket {ticket['ticket_id']} is {ticket['status']}. "
        "Our team replies within 24 hours."
    )


def _higher(first: str, second: str) -> str:
    """Return the more urgent of two priorities."""
    ranks = {name: index for index, name in enumerate(PRIORITIES)}
    return first if ranks.get(first, 1) >= ranks.get(second, 1) else second


class TicketDesk:
    """SQLite-backed tickets shared by the customer assistant and staff desk."""

    def __init__(
        self, db_path: str | Path = ":memory:", log_path: str | Path = "logs/copilot.jsonl"
    ) -> None:
        self.db_path = str(db_path)
        self.log_path = str(log_path)
        if self.db_path != ":memory:":
            Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
        self._db = sqlite3.connect(self.db_path, check_same_thread=False)
        self._db.row_factory = sqlite3.Row
        self._db.execute(
            "CREATE TABLE IF NOT EXISTS tickets ("
            "ticket_id TEXT PRIMARY KEY, customer_id TEXT NOT NULL, order_id TEXT, "
            "category TEXT NOT NULL, priority TEXT NOT NULL, status TEXT NOT NULL, "
            "reason TEXT NOT NULL, summary TEXT NOT NULL, chat_summary TEXT NOT NULL DEFAULT '', "
            "created_at TEXT NOT NULL, updated_at TEXT NOT NULL, "
            "staff_reply TEXT NOT NULL DEFAULT '', note TEXT NOT NULL DEFAULT '', "
            "sku TEXT, amount INTEGER, refund_reason TEXT)"
        )
        self._db.commit()

    def close(self) -> None:
        """Close the database connection."""
        self._db.close()

    def _next_id(self) -> str:
        row = self._db.execute(
            "SELECT ticket_id FROM tickets ORDER BY ticket_id DESC LIMIT 1"
        ).fetchone()
        number = int(row["ticket_id"].split("-")[1]) + 1 if row else 1
        return f"T-{number:04d}"

    def _find_open(self, customer_id: str, order_id: str | None, reason: str) -> dict | None:
        if order_id:
            row = self._db.execute(
                "SELECT * FROM tickets WHERE customer_id = ? AND order_id = ? "
                "AND status NOT IN ('resolved', 'closed') ORDER BY created_at LIMIT 1",
                (customer_id, order_id),
            ).fetchone()
        else:
            row = self._db.execute(
                "SELECT * FROM tickets WHERE customer_id = ? AND order_id IS NULL "
                "AND reason = ? AND status NOT IN ('resolved', 'closed') "
                "ORDER BY created_at LIMIT 1",
                (customer_id, reason),
            ).fetchone()
        return dict(row) if row else None

    def create(
        self,
        customer_id: str,
        reason: str,
        summary: str,
        category: str = "other",
        priority: str | None = None,
        order_id: str | None = None,
        chat_summary: str = "",
        refund: dict | None = None,
    ) -> dict:
        """Create a ticket or add a note to the matching open one."""
        if reason not in REASONS:
            return {"ok": False, "error": "Invalid ticket reason."}
        summary = (summary or "").strip()
        if not 1 <= len(summary) <= 200:
            return {"ok": False, "error": "Summary must be 1 to 200 characters."}
        category = category if category in CATEGORIES else "other"
        requested = priority if priority in PRIORITIES else REASONS[reason]
        chosen = _higher(requested, REASONS[reason])
        clean_order = normalize_order_id(order_id) if order_id else None
        clean_chat = mask_pii(chat_summary or "")[:500]
        refund = refund or {}

        existing = self._find_open(customer_id, clean_order, reason)
        if existing is not None:
            self.add_note(existing["ticket_id"], f"New handover: {summary}")
            return {
                "ok": True,
                "ticket_id": existing["ticket_id"],
                "status": existing["status"],
                "existing": True,
            }

        ticket_id = self._next_id()
        now = _now()
        self._db.execute(
            "INSERT INTO tickets (ticket_id, customer_id, order_id, category, priority, "
            "status, reason, summary, chat_summary, created_at, updated_at, staff_reply, "
            "note, sku, amount, refund_reason) "
            "VALUES (?, ?, ?, ?, ?, 'open', ?, ?, ?, ?, ?, '', '', ?, ?, ?)",
            (
                ticket_id,
                customer_id,
                clean_order,
                category,
                chosen,
                reason,
                summary,
                clean_chat,
                now,
                now,
                refund.get("sku"),
                refund.get("amount"),
                refund.get("refund_reason"),
            ),
        )
        self._db.commit()
        log_event(
            self.log_path,
            "ticket_created",
            customer_id=customer_id,
            ticket_id=ticket_id,
            reason=reason,
            priority=chosen,
        )
        if reason == "refund_review" and refund.get("amount") is not None:
            log_event(
                self.log_path,
                "refund_ticket",
                customer_id=customer_id,
                ticket_id=ticket_id,
                amount=refund["amount"],
            )
        return {"ok": True, "ticket_id": ticket_id, "status": "open", "existing": False}

    def get(self, ticket_id: str) -> dict | None:
        """Return every stored field of one ticket, or None."""
        row = self._db.execute(
            "SELECT * FROM tickets WHERE ticket_id = ?", (ticket_id,)
        ).fetchone()
        return dict(row) if row else None

    def for_customer(self, customer_id: str) -> list[dict]:
        """Return only the customer-facing fields of a customer's tickets."""
        rows = self._db.execute(
            "SELECT ticket_id, status, summary, order_id, staff_reply FROM tickets "
            "WHERE customer_id = ? ORDER BY created_at, ticket_id",
            (customer_id,),
        ).fetchall()
        return [dict(row) for row in rows]

    def open_tickets(self) -> list[dict]:
        """Return open tickets, urgent first, then oldest first."""
        rows = self._db.execute(
            "SELECT * FROM tickets WHERE status NOT IN ('resolved', 'closed')"
        ).fetchall()
        ranks = {name: index for index, name in enumerate(PRIORITIES)}
        tickets = [dict(row) for row in rows]
        return sorted(
            tickets,
            key=lambda ticket: (
                -ranks[ticket["priority"]],
                ticket["created_at"],
                ticket["ticket_id"],
            ),
        )

    def set_status(self, ticket_id: str, status: str) -> dict:
        """Change a ticket's status when T3 allows it."""
        ticket = self.get(ticket_id)
        if ticket is None:
            return {"ok": False, "error": "Ticket not found."}
        if status not in STATUSES:
            return {"ok": False, "error": "Invalid ticket status."}
        if status not in MOVES[ticket["status"]]:
            return {
                "ok": False,
                "error": f"Cannot change {ticket['status']} to {status}.",
            }
        self._db.execute(
            "UPDATE tickets SET status = ?, updated_at = ? WHERE ticket_id = ?",
            (status, _now(), ticket_id),
        )
        self._db.commit()
        log_event(
            self.log_path,
            "ticket_updated",
            customer_id=ticket["customer_id"],
            ticket_id=ticket_id,
            status=status,
        )
        return {"ok": True}

    def reply(self, ticket_id: str, text: str) -> dict:
        """Save a staff reply and move the ticket to waiting_on_customer."""
        ticket = self.get(ticket_id)
        if ticket is None:
            return {"ok": False, "error": "Ticket not found."}
        if "waiting_on_customer" not in MOVES[ticket["status"]]:
            return {"ok": False, "error": f"Cannot reply to a {ticket['status']} ticket."}
        self._db.execute(
            "UPDATE tickets SET staff_reply = ?, status = 'waiting_on_customer', "
            "updated_at = ? WHERE ticket_id = ?",
            (text, _now(), ticket_id),
        )
        self._db.commit()
        log_event(
            self.log_path,
            "ticket_updated",
            customer_id=ticket["customer_id"],
            ticket_id=ticket_id,
            status="waiting_on_customer",
        )
        return {"ok": True, "status": "waiting_on_customer"}

    def add_note(self, ticket_id: str, text: str) -> dict:
        """Append an internal note to a ticket."""
        ticket = self.get(ticket_id)
        if ticket is None:
            return {"ok": False, "error": "Ticket not found."}
        note = f"{ticket['note']}\n{text}" if ticket["note"] else text
        self._db.execute(
            "UPDATE tickets SET note = ?, updated_at = ? WHERE ticket_id = ?",
            (note, _now(), ticket_id),
        )
        self._db.commit()
        return {"ok": True}


def approve_refund_ticket(desk: TicketDesk, store, ticket_id: str) -> dict:
    """Recheck every rule and pay a refund ticket, or refuse it."""
    ticket = desk.get(ticket_id)
    if ticket is None:
        return {"ok": False, "error": "Ticket not found."}
    if ticket["status"] in {"resolved", "closed"}:
        return {"ok": False, "error": "Ticket is already finished."}
    if not ticket.get("sku") or ticket.get("amount") is None:
        return {"ok": False, "error": "This is not a refund ticket."}

    result = store.issue_refund(
        ticket["order_id"], ticket["sku"], ticket.get("refund_reason") or "damaged"
    )
    if not result.get("ok"):
        return {"ok": False, "error": result.get("error", "Refund refused.")}

    log_event(
        desk.log_path,
        "refund_paid",
        customer_id=ticket["customer_id"],
        refund_id=result["refund_id"],
        amount=result["amount"],
    )
    changed = desk.set_status(ticket_id, "resolved")
    if not changed.get("ok"):
        return changed
    desk.add_note(ticket_id, f"Refund {result['refund_id']} paid: Rs {result['amount']}.")
    return {"ok": True, "refund_id": result["refund_id"], "amount": result["amount"]}


def reject_refund_ticket(desk: TicketDesk, ticket_id: str, reason: str) -> dict:
    """Reply with the reason and resolve a refund ticket without paying."""
    if not (reason or "").strip():
        return {"ok": False, "error": "A reason is required."}
    replied = desk.reply(ticket_id, reason)
    if not replied.get("ok"):
        return replied
    changed = desk.set_status(ticket_id, "resolved")
    if not changed.get("ok"):
        return changed
    return {"ok": True, "status": "resolved"}
