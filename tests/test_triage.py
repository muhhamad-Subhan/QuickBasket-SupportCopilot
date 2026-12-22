"""Offline tests for structured ticket triage (R19 to R23)."""

from copilot.triage import (
    TicketTriage,
    apply_priority_rules,
    triage_fields,
    triage_message,
)
from tests.fakes import FakeChatModel


def triage(**changes):
    values = {
        "category": "other",
        "priority": "normal",
        "language": "english",
        "order_id": None,
        "summary": "Help",
        "needs_human": False,
    }
    values.update(changes)
    return TicketTriage(**values)


def test_R19_triage_uses_structured_output():
    model = FakeChatModel([triage(category="refund", priority="high")])
    result = triage_message("I want a refund", model)
    assert result.category == "refund"
    assert result.priority == "high"
    assert result.language == "english"


def test_R20_order_id_from_message_when_model_misses_it():
    result = apply_priority_rules(triage(order_id=None), "My order qb 1005 is late")
    assert result.order_id == "QB-1005"


def test_R20_model_order_id_is_normalized():
    assert apply_priority_rules(triage(order_id="qb1003"), "hello").order_id == "QB-1003"


def test_R21_safety_words_are_urgent_and_need_a_human():
    result = apply_priority_rules(
        triage(priority="low", needs_human=False), "I got a shock from the kettle"
    )
    assert result.priority == "urgent"
    assert result.needs_human is True


def test_R22_legal_words_keep_a_higher_priority():
    result = apply_priority_rules(
        triage(priority="urgent", needs_human=False), "I will post this on facebook"
    )
    assert result.priority == "urgent"
    assert result.needs_human is True
    assert apply_priority_rules(triage(priority="low"), "court").priority == "high"


def test_R23_summary_is_at_most_120_characters():
    result = apply_priority_rules(triage(summary="x" * 200), "hello")
    assert len(result.summary) == 120


def test_triage_failure_returns_no_fields():
    assert triage_fields("hello", FakeChatModel([])) == {}
