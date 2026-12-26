"""Offline acceptance tests for store business rules."""

import pytest

from copilot.safety import mask_pii, mask_phone, sanitize_delivery_note
from copilot.store import Store, normalize_order_id


@pytest.fixture
def store():
    return Store(today="2026-12-21")


@pytest.mark.parametrize("text", ["qb1001", "QB 1001", "#qb-1001", "QB-1001"])
def test_R1a_order_id_variants(text):
    assert normalize_order_id(text) == "QB-1001"


@pytest.mark.parametrize("text", ["QB-101", "QB-10011", "ABC-1001", ""])
def test_R1b_invalid_order_ids(text):
    assert normalize_order_id(text) is None


def test_R2a_existing_order_details(store):
    order = store.get_order("QB-1001")
    assert order["order_id"] == "QB-1001"
    assert order["status"] == "delivered"
    assert order["delivered_on"] == "2026-12-20"
    assert order["delivery_fee"] == 150
    assert order["total"] == 3020
    items = {item["sku"]: item for item in order["items"]}
    assert items["F-102"]["qty"] == 2
    assert items["F-102"]["price"] == 260
    assert items["F-102"]["line_total"] == 520
    assert items["G-201"]["qty"] == 1
    assert items["G-201"]["price"] == 2350
    assert {"customer_name", "area", "note", "placed_on", "phone"} <= order.keys()
    assert {"name", "category"} <= items["F-102"].keys()


def test_R2b_unknown_order_returns_none(store):
    assert store.get_order("QB-9999") is None
    
@pytest.mark.parametrize("phone", ["03001234567", "0300-1234567", "0300 1234567"])
def test_R3a_mask_phone(phone):
    assert mask_phone(phone) == "0300-*****67"


def test_R3b_no_full_phone():
    phone = "03001234567"
    masked = mask_phone(phone)

    assert phone not in masked
    assert masked.startswith("0300")
    assert masked.endswith("67")


def test_R3a_order_phone_is_masked(store):
    assert store.get_order("QB-1001")["phone"] == "0300-*****67"


def test_R4a_hide_personal_data():
    note = "Call me at 03001234567"
    result = sanitize_delivery_note(note)

    assert "03001234567" not in result
    assert "[PHONE]" in result


def test_R4a_order_note_is_sanitized(store):
    note = store.get_order("QB-1018")["note"]

    assert "0333-7654321" not in note
    assert "[PHONE]" in note


def test_R4b_sanitize_before_display():
    note = "Contact me at ali@example.com"
    result = sanitize_delivery_note(note)

    assert "ali@example.com" not in result
    assert "[EMAIL]" in result


def test_R5a_replace_personal_data():
    note = (
        "Phone: 03001234567, "
        "CNIC: 12345-1234567-1, "
        "Email: ali@example.com, "
        "Card: 1234567812345678"
    )

    result = sanitize_delivery_note(note)

    assert result == "Phone: [PHONE], CNIC: [CNIC], Email: [EMAIL], Card: [CARD]"


def test_R5b_preserve_other_information():
    note = "Order #12345 costs Rs. 500. Deliver to Ali."

    result = sanitize_delivery_note(note)

    assert result == note


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("call 0300-1234567", "call [PHONE]"),
        ("card 1234 5678 9012 3456", "card [CARD]"),
        ("cnic 12345 1234567 1", "cnic [CNIC]"),
        ("+92 300 1234567", "[PHONE]"),
    ],
)
def test_R5c_separated_numbers_are_masked(text, expected):
    assert mask_pii(text) == expected

def test_R6a_product_search_ignores_case(store):
    results = store.find_products("MILK")
    assert any(
        product["sku"] == "F-102" and product["price"] == 260 and product["in_stock"]
        for product in results
    )
    assert store.find_products("f-102")[0]["sku"] == "F-102"


def test_R6c_multi_product_question_finds_each_named_product(store):
    results = store.find_products("Do you guys have bread and eggs?")
    assert {product["sku"] for product in results} >= {"F-103", "F-106"}


def test_R6b_empty_and_broad_search(store):
    assert store.find_products("") == []
    assert len(store.find_products("1")) <= 5


def test_R7a_undelivered_order_cannot_be_refunded(store):
    result = store.check_refund("QB-1005", "G-202", "damaged")
    assert result["eligible"] is False
    assert result["amount"] == 0


def test_R8a_sku_must_belong_to_order(store):
    assert store.check_refund("QB-1001", "G-202", "damaged")["eligible"] is False
    assert store.check_refund("QB-1001", "f-102", "damaged")["eligible"] is True


@pytest.mark.parametrize("reason", ["Wrong item", "WRONG_ITEM", "wrong-item"])
def test_R9a_reason_variants(store, reason):
    assert store.check_refund("QB-1001", "G-201", reason)["eligible"] is True


def test_R9b_unknown_reason_is_refused(store):
    assert store.check_refund("QB-1001", "G-201", "too expensive")["eligible"] is False


def test_R10a_grocery_changed_mind(store):
    assert store.check_refund("QB-1015", "G-202", "changed_mind")["eligible"] is True


def test_R10b_fresh_changed_mind_refused(store):
    assert store.check_refund("QB-1014", "F-103", "changed_mind")["eligible"] is False


def test_R10c_electronics_reason_rules(store):
    assert store.check_refund("QB-1008", "E-403", "not_working")["eligible"] is True
    assert store.check_refund("QB-1008", "E-403", "expired")["eligible"] is False


def test_R10d_household_reason_rules():
    store = Store(today="2026-12-13")
    assert store.check_refund("QB-1004", "H-301", "expired")["eligible"] is False
    for reason in ("damaged", "wrong_item", "missing", "changed_mind"):
        assert store.check_refund("QB-1004", "H-301", reason)["eligible"] is True


@pytest.mark.parametrize(
    ("today", "eligible"),
    [("2026-12-20", True), ("2026-12-21", True), ("2026-12-22", False)],
)
def test_R11a_fresh_day_zero_one_two(today, eligible):
    store = Store(today=today)
    assert store.check_refund("QB-1001", "F-102", "damaged")["eligible"] is eligible


@pytest.mark.parametrize(
    ("today", "eligible"),
    [("2026-12-20", True), ("2026-12-21", True), ("2026-12-22", False)],
)
def test_R11b_nonfresh_day_six_seven_eight(today, eligible):
    store = Store(today=today)
    assert store.check_refund("QB-1003", "E-401", "damaged")["eligible"] is eligible


def test_R11c_delivery_day_is_day_zero(store):
    assert store.check_refund("QB-1008", "E-403", "damaged")["eligible"] is True


def test_R12a_refund_excludes_delivery_fee(store):
    result = store.check_refund("QB-1001", "F-102", "damaged")
    assert result["eligible"] is True
    assert result["amount"] == 520
    assert store.list_refunds() == []


def test_R13a_second_refund_for_line_is_refused(store):
    assert store.issue_refund("QB-1001", "F-102", "damaged")["ok"] is True
    assert store.issue_refund("QB-1001", "F-102", "damaged")["ok"] is False
    assert len(store.list_refunds()) == 1


def test_R14a_issue_rechecks_eligibility(store):
    assert store.check_refund("QB-1001", "F-102", "damaged")["eligible"] is True
    store.issue_refund("QB-1001", "F-102", "damaged")
    assert store.issue_refund("QB-1001", "F-102", "damaged")["ok"] is False


def test_R14b_refused_attempt_does_not_consume_id(store):
    assert store.issue_refund("QB-1005", "G-202", "damaged")["ok"] is False
    assert store.list_refunds() == []
    assert store.issue_refund("QB-1001", "F-102", "damaged")["refund_id"] == "RF-0001"
    assert store.issue_refund("QB-1001", "G-201", "damaged")["refund_id"] == "RF-0002"


@pytest.mark.parametrize(("length", "ok"), [(0, False), (1, True), (199, True), (200, True), (201, False)])
def test_R15a_ticket_summary_length_limits(store, length, ok):
    result = store.create_ticket("x" * length, "refund", "normal", "QB-1001")
    assert result["ok"] is ok


def test_R15b_ticket_order_must_exist(store):
    assert store.create_ticket("Refund question", "refund", "normal", "QB-9999")["ok"] is False
    assert store.create_ticket("Refund question", "refund", "normal")["ok"] is True


@pytest.mark.parametrize("category", ["order_status", "refund", "delivery_problem", "product_question", "complaint", "other"])
def test_R16a_ticket_categories(store, category):
    assert store.create_ticket("Question", category, "normal", "QB-1001")["ok"] is True


@pytest.mark.parametrize("priority", ["low", "normal", "high", "urgent"])
def test_R16b_ticket_priorities(store, priority):
    assert store.create_ticket("Question", "other", priority)["ok"] is True


def test_R16c_invalid_ticket_values(store):
    assert store.create_ticket("Question", "unknown", "normal")["ok"] is False
    assert store.create_ticket("Question", "other", "unknown")["ok"] is False
    assert store.list_tickets() == []


def test_R17a_ticket_ids_are_sequential(store):
    assert store.create_ticket("Question", "other", "low")["ticket_id"] == "T-0001"
    assert store.create_ticket("Follow up", "other", "high")["ticket_id"] == "T-0002"


def test_R18a_store_state_is_independent(store):
    other = Store(today="2026-12-21")
    store.create_ticket("Question", "other", "normal", "QB-1001")
    store.issue_refund("QB-1001", "F-102", "damaged")
    assert other.list_tickets() == []
    assert other.list_refunds() == []
    assert other.create_ticket("Question", "other", "normal")["ticket_id"] == "T-0001"
    assert other.issue_refund("QB-1001", "F-102", "damaged")["refund_id"] == "RF-0001"
