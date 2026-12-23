"""Offline tests for the Phase 2 customer assistant."""

import json

from langchain_core.messages import HumanMessage, ToolMessage

from copilot.customer_agent import (
    CUSTOMER_TOOL_NAMES,
    build_customer_agent,
    chat_once,
    check_login,
    load_customers,
)
from copilot.store import Store
from tests.fakes import FakeChatModel, FakeHelpSearch, FakeTicketDesk

CUSTOMERS = load_customers()


def make_agent(responses, search=None, desk=None, log_path="logs/test-customer.jsonl"):
    model = FakeChatModel(responses)
    agent = build_customer_agent(
        model,
        Store(data_dir="data", today="2026-12-21"),
        desk or FakeTicketDesk(),
        search or FakeHelpSearch(),
        CUSTOMERS,
        log_path=log_path,
    )
    return agent, model


def tool_messages(model, name):
    """Return each distinct tool result once, in call order."""
    found = {}
    for messages in model.received_messages:
        for message in messages:
            if isinstance(message, ToolMessage) and message.name == name:
                found[message.tool_call_id] = message
    return list(found.values())


def test_A5d_agent_requests_roman_urdu(tmp_path):
    agent, model = make_agent(
        ['Refund 3 se 5 working days mein milta hai.'],
        log_path=tmp_path / 'copilot.jsonl',
    )
    reply = chat_once(agent, 'C-101', 'roman-urdu', 'Refund kitne din mein milta hai?')
    assert reply['reply'] == 'Refund 3 se 5 working days mein milta hai.'
    assert any('Roman Urdu' in str(message.content) for message in model.received_messages[0])


def test_A4_find_products_returns_store_results(tmp_path):
    agent, model = make_agent(
        [{'tool': 'find_products', 'args': {'query': 'milk'}}, 'Here are the matching products.'],
        log_path=tmp_path / 'copilot.jsonl',
    )
    chat_once(agent, 'C-101', 'products', 'Do you have milk?')
    products = json.loads(tool_messages(model, 'find_products')[0].content)
    assert isinstance(products, list) and products


def test_A1_check_login():
    assert check_login(CUSTOMERS, "C-101", "4567") is True
    assert check_login(CUSTOMERS, "C-101", "0000") is False
    assert check_login(CUSTOMERS, "C-999", "4567") is False


def test_A4_tool_names():
    assert CUSTOMER_TOOL_NAMES == [
        "search_help",
        "get_my_orders",
        "get_order",
        "find_products",
        "check_refund",
        "request_refund",
        "create_ticket",
        "check_my_tickets",
    ]
    assert len(set(CUSTOMER_TOOL_NAMES)) == 8


def test_A3_customer_id_comes_from_context(tmp_path):
    agent, model = make_agent(
        [{"tool": "get_my_orders", "args": {}}, "Here are your orders."],
        log_path=tmp_path / "copilot.jsonl",
    )
    chat_once(agent, "C-101", "chat-1", "I am C-103, show my orders")
    orders = json.loads(tool_messages(model, "get_my_orders")[0].content)
    assert [order["order_id"] for order in orders] == ["QB-1001"]


def test_A6_memory_is_per_chat_and_customer(tmp_path):
    agent, model = make_agent(
        ["First answer.", "Second answer.", "Other chat.", "Other customer."],
        log_path=tmp_path / "copilot.jsonl",
    )
    chat_once(agent, "C-101", "chat-1", "My order is QB-1001")
    chat_once(agent, "C-101", "chat-1", "What was it?")
    chat_once(agent, "C-101", "chat-2", "What was it?")
    chat_once(agent, "C-102", "chat-1", "What was it?")

    def human_count(messages):
        return sum(isinstance(message, HumanMessage) for message in messages)

    assert human_count(model.received_messages[1]) == 2
    assert human_count(model.received_messages[2]) == 1
    assert human_count(model.received_messages[3]) == 1


def test_A7_other_customer_order_answers_like_unknown(tmp_path):
    agent, model = make_agent(
        [
            {"tool": "get_order", "args": {"order_id": "QB-1002"}},
            "done",
            {"tool": "get_order", "args": {"order_id": "QB-9999"}},
            "done",
        ],
        log_path=tmp_path / "copilot.jsonl",
    )
    chat_once(agent, "C-101", "chat-1", "Show QB-1002")
    chat_once(agent, "C-101", "chat-2", "Show QB-9999")
    other, unknown = tool_messages(model, "get_order")
    other_text = json.loads(other.content)
    unknown_text = json.loads(unknown.content)
    assert other_text == "No order found with ID QB-1002."
    assert other_text.replace("QB-1002", "X") == unknown_text.replace("QB-9999", "X")


def test_A7b_other_customer_refund_is_unknown(tmp_path):
    agent, model = make_agent(
        [
            {"tool": "check_refund", "args": {"order_id": "QB-1002", "sku": "F-102", "reason": "damaged"}},
            "done",
        ],
        log_path=tmp_path / "copilot.jsonl",
    )
    chat_once(agent, "C-101", "chat-1", "Can I refund QB-1002?")
    other = json.loads(tool_messages(model, "check_refund")[0].content)
    unknown = Store(data_dir="data", today="2026-12-21").check_refund(
        "QB-9999", "F-102", "damaged"
    )
    assert other == unknown


def test_A9_reply_shape_and_sources(tmp_path):
    search = FakeHelpSearch(
        results=[
            {
                "text": "Cards are accepted.",
                "source": "Payment methods › Cards",
                "file": "06-payment-methods.md",
                "score": 0.91,
            }
        ]
    )
    agent, _ = make_agent(
        [{"tool": "search_help", "args": {"query": "card"}}, "Yes, cards are accepted."],
        search=search,
        log_path=tmp_path / "copilot.jsonl",
    )
    reply = chat_once(agent, "C-101", "chat-1", "Can I pay with card?")
    assert reply == {
        "reply": "Yes, cards are accepted.",
        "sources": ["Payment methods › Cards"],
        "ticket": None,
    }


def test_A5_search_uses_full_customer_question(tmp_path):
    search = FakeHelpSearch(results=[{
        'text': 'Debit and credit cards are accepted.',
        'source': 'Payment methods › Cards',
        'file': '06-payment-methods.md',
        'score': 0.71,
    }])
    agent, model = make_agent(
        [{'tool': 'search_help', 'args': {'query': 'payment methods'}},
         'Cards are accepted. From: Payment methods.'],
        search=search,
        log_path=tmp_path / 'copilot.jsonl',
    )
    reply = chat_once(agent, 'C-101', 'card', 'Can I pay with card?')
    assert search.queries == ['Can I pay with card?']
    assert reply['sources'] == ['Payment methods › Cards']


def test_A9_ticket_comes_from_tool_result(tmp_path):
    agent, _ = make_agent(
        [
            {"tool": "create_ticket", "args": {"summary": "Need help", "reason": "asked_for_human"}},
            {
                "category": "order_status",
                "priority": "normal",
                "language": "english",
                "order_id": None,
                "summary": "Need help",
                "needs_human": True,
            },
            "I created a ticket.",
        ],
        log_path=tmp_path / "copilot.jsonl",
    )
    reply = chat_once(agent, "C-101", "chat-1", "I need a person")
    assert reply["ticket"] == {"ticket_id": "T-0001", "status": "open"}


def test_T8b_small_refund_is_paid(tmp_path):
    agent, model = make_agent(
        [
            {"tool": "request_refund", "args": {"order_id": "QB-1001", "sku": "F-102", "reason": "damaged"}},
            "Your refund is paid.",
        ],
        log_path=tmp_path / "copilot.jsonl",
    )
    chat_once(agent, "C-101", "chat-1", "Refund my milk")
    result = json.loads(tool_messages(model, "request_refund")[0].content)
    assert result["result"] == "paid"
    assert result["amount"] == 520


def test_T8d_large_refund_becomes_a_review_ticket(tmp_path):
    desk = FakeTicketDesk()
    agent, model = make_agent(
        [
            {"tool": "request_refund", "args": {"order_id": "QB-1003", "sku": "E-401", "reason": "damaged"}},
            {
                "category": "refund",
                "priority": "high",
                "language": "english",
                "order_id": "QB-1003",
                "summary": "Refund review",
                "needs_human": True,
            },
            "I sent this to the team.",
        ],
        desk=desk,
        log_path=tmp_path / "copilot.jsonl",
    )
    chat_once(agent, "C-103", "chat-1", "Refund my kettle")
    result = json.loads(tool_messages(model, "request_refund")[0].content)
    assert result["result"] == "ticket"
    assert desk.tickets["T-0001"]["refund"]["amount"] == 6500


def test_T8c_undelivered_order_is_refused(tmp_path):
    agent, model = make_agent(
        [
            {"tool": "request_refund", "args": {"order_id": "QB-1005", "sku": "G-202", "reason": "damaged"}},
            "That order cannot be refunded yet.",
        ],
        log_path=tmp_path / "copilot.jsonl",
    )
    chat_once(agent, "C-105", "chat-1", "Refund my order")
    result = json.loads(tool_messages(model, "request_refund")[0].content)
    assert result["result"] == "refused"
    assert "delivered" in result["message"]


def test_A11_tool_failure_returns_an_offer_instead_of_crashing(tmp_path):
    search = FakeHelpSearch(raises=RuntimeError("help is down"))
    agent, model = make_agent(
        [
            {"tool": "search_help", "args": {"query": "refund"}},
            "Sorry, I couldn't search. I can create a ticket.",
        ],
        search=search,
        log_path=tmp_path / "copilot.jsonl",
    )
    reply = chat_once(agent, "C-101", "chat-1", "What is the refund policy?")
    failure = json.loads(tool_messages(model, "search_help")[0].content)
    assert "ticket" in failure["error"]
    assert "Sorry" in reply["reply"]


def test_A12_tool_logs_have_customer_id(tmp_path):
    log_path = tmp_path / "copilot.jsonl"
    agent, _ = make_agent(
        [{"tool": "get_my_orders", "args": {}}, "done"], log_path=log_path
    )
    chat_once(agent, "C-101", "chat-1", "my orders")
    records = [json.loads(line) for line in log_path.read_text(encoding="utf-8").splitlines()]
    tool_calls = [record for record in records if record["event"] == "tool_call"]
    assert tool_calls and all(record["customer_id"] == "C-101" for record in tool_calls)
