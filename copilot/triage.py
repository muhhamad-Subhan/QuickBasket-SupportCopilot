"""Structured ticket triage with the Phase 1 R19 to R23 rules."""

from __future__ import annotations

import re
from typing import Literal

from pydantic import BaseModel

from copilot.store import normalize_order_id
from copilot.tickets import PRIORITIES, detect_handover

TRIAGE_INSTRUCTIONS = (
    "Triage one QuickBasket customer message. Choose the category, the priority, "
    "the language (english, urdu, roman_urdu or mixed), the QuickBasket order ID if "
    "one appears, a one-line summary and whether a human must handle it. "
    "Use only the allowed values in the schema."
)


class TicketTriage(BaseModel):
    """The fixed triage result shape from R19."""

    category: Literal[
        "order_status",
        "refund",
        "delivery_problem",
        "product_question",
        "complaint",
        "other",
    ]
    priority: Literal["low", "normal", "high", "urgent"]
    language: Literal["english", "urdu", "roman_urdu", "mixed"]
    order_id: str | None = None
    summary: str
    needs_human: bool


_ORDER_IN_TEXT = re.compile(r"\b#?\s*qb(?:\s*-\s*|\s*)(\d{4})\b", re.IGNORECASE)


def _order_id_in(text: str) -> str | None:
    """Return the first QuickBasket order ID in a longer text, if any."""
    exact = normalize_order_id(text or "")
    if exact:
        return exact
    match = _ORDER_IN_TEXT.search(text or "")
    return f"QB-{match.group(1)}" if match else None


def apply_priority_rules(triage: TicketTriage, text: str) -> TicketTriage:
    """Apply R20 to R23 in plain Python and return a new triage result."""
    order_id = _order_id_in(triage.order_id or "") or _order_id_in(text)

    priority = triage.priority
    needs_human = triage.needs_human
    handover = detect_handover(text)
    if handover == "safety":
        priority = "urgent"
        needs_human = True
    elif handover == "legal":
        ranks = {name: index for index, name in enumerate(PRIORITIES)}
        if ranks[priority] < ranks["high"]:
            priority = "high"
        needs_human = True

    summary = " ".join((triage.summary or text).split())[:120]
    return triage.model_copy(
        update={
            "order_id": order_id,
            "priority": priority,
            "needs_human": needs_human,
            "summary": summary,
        }
    )


def triage_message(text: str, model) -> TicketTriage:
    """Ask the model once for a structured triage, then apply the fixed rules."""
    structured = model.with_structured_output(TicketTriage)
    result = structured.invoke(
        [
            {"role": "system", "content": TRIAGE_INSTRUCTIONS},
            {"role": "user", "content": text},
        ]
    )
    if isinstance(result, dict):
        result = TicketTriage(**result)
    return apply_priority_rules(result, text)


def triage_fields(text: str, model) -> dict:
    """Return triage fields for a ticket, or an empty dict when triage fails."""
    try:
        result = triage_message(text, model)
    except Exception:
        return {}
    return {
        "category": result.category,
        "priority": result.priority,
        "order_id": result.order_id,
    }
