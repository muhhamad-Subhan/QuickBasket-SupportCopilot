"""Offline tests for the Phase 2 ticket desk, persistence and refund reviews."""

from copilot.store import Store
from copilot.tickets import (
    REASONS,
    TicketDesk,
    approve_refund_ticket,
    detect_handover,
    reject_refund_ticket,
)


def make_desk(tmp_path, name="tickets.db"):
    return TicketDesk(tmp_path / name)


def make_store(tmp_path, name="store.db"):
    return Store(today="2026-12-21", db_path=tmp_path / name)


def test_T1_ticket_desk_persists_after_restart(tmp_path):
    created = make_desk(tmp_path).create("C-101", "not_found", "Where is my order?")
    reopened = TicketDesk(tmp_path / "tickets.db")
    assert reopened.get(created["ticket_id"])["summary"] == "Where is my order?"


def test_X3_store_refunds_and_tickets_persist(tmp_path):
    first = make_store(tmp_path)
    ticket = first.create_ticket("Question", "other", "normal", "QB-1001")
    refund = first.issue_refund("QB-1001", "F-102", "damaged")

    second = make_store(tmp_path)
    assert second.list_tickets()[0]["ticket_id"] == ticket["ticket_id"]
    assert second.list_refunds()[0]["refund_id"] == refund["refund_id"]
    assert second.issue_refund("QB-1001", "F-102", "damaged")["ok"] is False
    assert second.issue_refund("QB-1001", "G-201", "damaged")["refund_id"] == "RF-0002"


def test_T2_refund_ticket_has_every_field(tmp_path):
    desk = make_desk(tmp_path)
    created = desk.create(
        "C-101",
        "refund_review",
        "Refund review",
        order_id="QB-1003",
        refund={"sku": "E-401", "amount": 6500, "refund_reason": "damaged"},
    )
    ticket = desk.get(created["ticket_id"])
    assert {
        "ticket_id",
        "customer_id",
        "order_id",
        "category",
        "priority",
        "status",
        "reason",
        "summary",
        "chat_summary",
        "created_at",
        "updated_at",
        "staff_reply",
        "note",
        "sku",
        "amount",
    } <= ticket.keys()
    assert ticket["sku"] == "E-401" and ticket["amount"] == 6500


def test_T2_summary_limits(tmp_path):
    desk = make_desk(tmp_path)
    assert desk.create("C-101", "not_found", "x" * 201)["ok"] is False
    assert desk.create("C-101", "not_found", "")["ok"] is False
    assert desk.create("C-101", "not_found", "x" * 200)["ok"] is True


def test_T2_chat_summary_hides_personal_data_and_is_short(tmp_path):
    desk = make_desk(tmp_path)
    created = desk.create(
        "C-101", "not_found", "Help", chat_summary="Call 03001234567 " + "x" * 600
    )
    summary = desk.get(created["ticket_id"])["chat_summary"]
    assert "[PHONE]" in summary
    assert "03001234567" not in summary
    assert len(summary) <= 500


def test_T3_status_moves(tmp_path):
    desk = make_desk(tmp_path)
    ticket_id = desk.create("C-101", "not_found", "Help")["ticket_id"]
    for status in ("in_progress", "waiting_on_customer", "resolved", "closed"):
        assert desk.set_status(ticket_id, status)["ok"] is True
    assert desk.set_status(ticket_id, "open")["ok"] is False
    assert desk.set_status(ticket_id, "unknown")["ok"] is False


def test_T4_reason_priorities_and_higher_given_priority(tmp_path):
    desk = make_desk(tmp_path)
    for index, reason in enumerate(REASONS):
        ticket_id = desk.create(f"C-{index}", reason, "Help")["ticket_id"]
        assert desk.get(ticket_id)["priority"] == REASONS[reason]
    raised = desk.create("C-90", "not_found", "Help", priority="urgent")["ticket_id"]
    assert desk.get(raised)["priority"] == "urgent"


def test_T5_detect_handover_phrases_and_order():
    assert detect_handover("I want to talk to a person") == "asked_for_human"
    assert detect_handover("BANDAY   se baat karni hai") == "asked_for_human"
    assert detect_handover("There is fire and I want a human") == "safety"
    assert detect_handover("I will call my lawyer") == "legal"
    assert detect_handover("Where is my order?") is None


def test_T6_reason_priority_is_kept(tmp_path):
    desk = make_desk(tmp_path)
    ticket_id = desk.create("C-101", "safety", "Fire", priority="normal")["ticket_id"]
    assert desk.get(ticket_id)["priority"] == "urgent"


def test_T7_open_ticket_is_reused_with_a_note(tmp_path):
    desk = make_desk(tmp_path)
    first = desk.create("C-101", "not_found", "First question", order_id="QB-1001")
    second = desk.create("C-101", "not_found", "Second question", order_id="QB-1001")
    assert second["ticket_id"] == first["ticket_id"]
    assert second["existing"] is True
    assert "Second question" in desk.get(first["ticket_id"])["note"]


def test_T8_approve_pays_a_refund_ticket(tmp_path):
    desk = make_desk(tmp_path)
    store = make_store(tmp_path)
    ticket_id = desk.create(
        "C-101", "refund_review", "Refund review", order_id="QB-1001",
        refund={"sku": "F-102", "amount": 520, "refund_reason": "damaged"},
    )["ticket_id"]
    result = approve_refund_ticket(desk, store, ticket_id)
    assert result["ok"] is True
    assert result["refund_id"] == "RF-0001"
    assert desk.get(ticket_id)["status"] == "resolved"
    assert store.list_refunds()[0]["amount"] == 520


def test_T8_store_and_desk_share_one_database(tmp_path):
    db = tmp_path / "quickbasket.db"
    desk = TicketDesk(db)
    store = Store(today="2026-12-21", db_path=db)
    ticket_id = desk.create(
        "C-101", "refund_review", "Refund review", order_id="QB-1001",
        refund={"sku": "F-102", "amount": 520, "refund_reason": "damaged"},
    )["ticket_id"]
    result = approve_refund_ticket(desk, store, ticket_id)
    assert result["ok"] is True
    assert Store(today="2026-12-21", db_path=db).list_refunds()[0]["refund_id"] == result["refund_id"]


def test_T8_approve_rechecks_every_rule(tmp_path):
    desk = make_desk(tmp_path)
    store = make_store(tmp_path)
    store.issue_refund("QB-1001", "F-102", "damaged")
    ticket_id = desk.create(
        "C-101", "refund_review", "Refund review", order_id="QB-1001",
        refund={"sku": "F-102", "amount": 520, "refund_reason": "damaged"},
    )["ticket_id"]
    result = approve_refund_ticket(desk, store, ticket_id)
    assert result["ok"] is False
    assert len(store.list_refunds()) == 1
    assert desk.get(ticket_id)["status"] == "open"


def test_T11_open_tickets_urgent_first_then_oldest(tmp_path):
    desk = make_desk(tmp_path)
    normal = desk.create("C-101", "not_found", "Normal")["ticket_id"]
    urgent = desk.create("C-102", "safety", "Urgent")["ticket_id"]
    high = desk.create("C-103", "legal", "High")["ticket_id"]
    resolved = desk.create("C-104", "not_found", "Done")["ticket_id"]
    desk.set_status(resolved, "resolved")
    assert [ticket["ticket_id"] for ticket in desk.open_tickets()] == [
        urgent,
        high,
        normal,
    ]


def test_T11_reply_moves_to_waiting_on_customer(tmp_path):
    desk = make_desk(tmp_path)
    ticket_id = desk.create("C-101", "not_found", "Help")["ticket_id"]
    assert desk.reply(ticket_id, "Your rider is on the way")["ok"] is True
    ticket = desk.get(ticket_id)
    assert ticket["status"] == "waiting_on_customer"
    assert ticket["staff_reply"] == "Your rider is on the way"


def test_T11_reject_refund_ticket_resolves_with_reason(tmp_path):
    desk = make_desk(tmp_path)
    ticket_id = desk.create(
        "C-101", "refund_review", "Refund review", order_id="QB-1001",
        refund={"sku": "F-102", "amount": 520, "refund_reason": "damaged"},
    )["ticket_id"]
    result = reject_refund_ticket(desk, ticket_id, "Outside the refund window")
    ticket = desk.get(ticket_id)
    assert result["ok"] is True
    assert ticket["status"] == "resolved"
    assert ticket["staff_reply"] == "Outside the refund window"


def test_T11_staff_cli_reply_and_status(tmp_path, capsys):
    from copilot.cli import staff_command

    db = tmp_path / "cli.db"
    desk = TicketDesk(db)
    store = Store(today="2026-12-21", db_path=db)
    log_path = tmp_path / "copilot.jsonl"
    ticket_id = desk.create("C-101", "not_found", "Help")["ticket_id"]

    staff_command(["reply", ticket_id, "We are on it"], store=store, desk=desk, log_path=log_path)
    assert desk.get(ticket_id)["status"] == "waiting_on_customer"
    staff_command(["status", ticket_id, "resolved"], store=store, desk=desk, log_path=log_path)
    assert desk.get(ticket_id)["status"] == "resolved"
    assert "ticket_updated" in log_path.read_text(encoding="utf-8")
    capsys.readouterr()


def test_T10_other_customer_tickets_are_not_listed(tmp_path):
    desk = make_desk(tmp_path)
    desk.create("C-101", "not_found", "Mine")
    desk.create("C-102", "not_found", "Theirs")
    assert [ticket["summary"] for ticket in desk.for_customer("C-101")] == ["Mine"]


def test_T10_customer_ticket_view_has_only_public_fields(tmp_path):
    desk = make_desk(tmp_path)
    desk.create("C-101", "not_found", "Help", chat_summary="private", order_id="QB-1001")
    ticket = desk.for_customer("C-101")[0]
    assert set(ticket) == {"ticket_id", "status", "summary", "order_id", "staff_reply"}
