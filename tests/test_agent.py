"""Offline acceptance tests for the support agent."""

from langgraph.checkpoint.memory import InMemorySaver

from copilot.agent import TOOL_NAMES, build_agent
from copilot.store import Store
from tests.fakes import FakeChatModel


def make_agent(responses, store=None):
    model = FakeChatModel(responses)
    agent = build_agent(
        model,
        store or Store(today="2026-12-21"),
        checkpointer=InMemorySaver(),
    )
    return agent, model


def run_message(agent, text, thread_id="chat-a"):
    return agent.invoke(
        {"messages": [{"role": "user", "content": text}]},
        config={"configurable": {"thread_id": thread_id}},
    )


def test_R24a_order_tool():
    agent, _ = make_agent(
        [
            {"tool": "get_order", "args": {"order_id": "QB-1001"}},
            "Order QB-1001 was delivered.",
        ]
    )

    result = run_message(agent, "Where is order QB-1001?")

    assert result["messages"][-1].content == "Order QB-1001 was delivered."
    assert any(getattr(message, "name", None) == "get_order" for message in result["messages"])


def test_R24c_exact_tools():
    assert TOOL_NAMES == [
        "get_order",
        "find_products",
        "check_refund",
        "issue_refund",
        "create_ticket",
    ]


def test_R24b_refund_issuance_pauses_for_staff():
    agent, _ = make_agent(
        [{"tool": "issue_refund", "args": {
            "order_id": "QB-1001", "sku": "F-102", "reason": "damaged"
        }}]
    )

    result = run_message(agent, "Refund the damaged milk on QB-1001.")

    assert "__interrupt__" in result


def test_L6a_staff_refund_decision_is_logged_and_resumes(tmp_path):
    from copilot.cli import resume_refund_after_staff_decision

    class PausedAgent:
        def __init__(self):
            self.resume_command = None
            self.config = None

        def invoke(self, command, config):
            self.resume_command = command
            self.config = config
            return {"resumed": True}

    agent = PausedAgent()
    log_path = tmp_path / "copilot.jsonl"

    result = resume_refund_after_staff_decision(
        agent, "chat-a", "reject", "Customer did not provide proof", str(log_path)
    )

    assert result == {"resumed": True}
    assert agent.config == {"configurable": {"thread_id": "chat-a"}}
    assert agent.resume_command.resume["decisions"][0]["type"] == "reject"
    import json
    event = json.loads(log_path.read_text(encoding="utf-8"))
    assert event["event"] == "approval"
    assert event["tool"] == "issue_refund"
    assert event["decision"] == "reject"
    assert event["reason"] == "Customer did not provide proof"


def test_R25a_order_facts_come_from_store():
    agent, _ = make_agent(
        [
            {"tool": "get_order", "args": {"order_id": "QB-1001"}},
            "QB-1001 includes Fresh milk (1 litre).",
        ]
    )

    result = run_message(agent, "What is in QB-1001?")

    assert "Fresh milk (1 litre)" in result["messages"][-1].content


def test_R25b_ineligible_refund_is_not_promised():
    agent, _ = make_agent(
        [
            {"tool": "check_refund", "args": {
                "order_id": "QB-1005", "sku": "G-202", "reason": "damaged"
            }},
            "This order is not eligible for a refund.",
        ]
    )

    result = run_message(agent, "Refund G-202 on QB-1005.")

    assert "not eligible" in result["messages"][-1].content.lower()
    assert not any(
        getattr(message, "name", None) == "issue_refund"
        for message in result["messages"]
    )


def test_R25c_unresolved_issue_creates_ticket():
    agent, _ = make_agent(
        [
            {"tool": "create_ticket", "args": {
                "summary": "Need help with an unresolved complaint",
                "category": "complaint",
                "priority": "normal",
            }},
            "I created a support ticket for the team.",
        ]
    )

    result = run_message(agent, "I need help with an unresolved complaint.")

    assert "ticket" in result["messages"][-1].content.lower()


def test_complaint_about_rude_rider_creates_ticket_before_reply():
    agent, model = make_agent(
        [
            {
                "tool": "create_ticket",
                "args": {
                    "summary": "Rider was rude to customer's mother",
                    "category": "complaint",
                    "priority": "normal",
                },
            },
            "I have created a complaint ticket for the team.",
        ]
    )

    result = run_message(agent, "Your rider was very rude to my mother. This is not acceptable.")

    first_ai = next(message for message in result["messages"] if getattr(message, "tool_calls", []))
    assert first_ai.tool_calls[0]["name"] == "create_ticket"
    assert "ticket" in result["messages"][-1].content.lower()
    assert "rude or abusive behavior by a rider or staff member" in str(model.received_messages[0][0].content)


def test_R25d_reply_uses_customer_language():
    agent, _ = make_agent(["Aap ka order QB-1001 deliver ho chuka hai."])

    result = run_message(agent, "Mera order QB-1001 kahan hai?")

    assert "Aap ka order" in result["messages"][-1].content


def test_R26a_same_chat_remembers_order_id():
    agent, model = make_agent([
        "I found order QB-1001.",
        "It was delivered on 2026-12-20.",
    ])
    run_message(agent, "Please check QB-1001.", "chat-a")

    run_message(agent, "When was it delivered?", "chat-a")

    second_call_messages = model.received_messages[1]
    assert any("QB-1001" in str(message.content) for message in second_call_messages)


def test_R26b_different_chat_has_no_previous_history():
    agent, model = make_agent(["I found QB-1001.", "Which order do you mean?"])
    run_message(agent, "Check QB-1001.", "chat-a")

    run_message(agent, "Where is my order?", "chat-b")

    second_call_messages = model.received_messages[1]
    assert not any("QB-1001" in str(message.content) for message in second_call_messages)


def test_R27a_tool_progress_is_available_for_cli(monkeypatch, capsys):
    from copilot.cli import display_tool_progress

    display_tool_progress("get_order")

    assert "get_order" in capsys.readouterr().out


def test_cli_displays_text_from_provider_content_blocks(tmp_path, capsys):
    from langchain_core.messages import AIMessage

    from copilot.cli import _print_streamed_updates

    class BlockReplyAgent:
        def stream(self, *_args, **_kwargs):
            yield {
                "model": {
                    "messages": [
                        AIMessage(content=[{"type": "text", "text": "Hello from QuickBasket."}])
                    ]
                }
            }

    _print_streamed_updates(BlockReplyAgent(), "hi", "block-chat", str(tmp_path / "log.jsonl"))

    assert "Hello from QuickBasket." in capsys.readouterr().out


def test_R27b_chat_commands_are_recognized():
    from copilot.cli import CHAT_NEW_COMMAND, CHAT_EXIT_COMMAND

    assert CHAT_NEW_COMMAND == "new"
    assert CHAT_EXIT_COMMAND == "exit"


def test_R28a_tool_failure_returns_safe_reply_and_chat_continues():
    store = Store(today="2026-12-21")
    store.get_order = lambda _order_id: (_ for _ in ()).throw(RuntimeError("store failure"))
    agent, _ = make_agent(
        [
            {"tool": "get_order", "args": {"order_id": "QB-1001"}},
            "I’m sorry, that lookup failed. I can create a ticket for the team.",
            "I can still help with another question.",
        ],
        store,
    )

    first = run_message(agent, "Check QB-1001.")
    second = run_message(agent, "Can you still help?", "chat-a")

    assert "sorry" in first["messages"][-1].content.lower()
    assert second["messages"][-1].content == "I can still help with another question."


def test_R29a_agent_uses_passed_model():
    agent, model = make_agent(["Hello from the configured model."])

    result = run_message(agent, "Hello.")

    assert result["messages"][-1].content == "Hello from the configured model."
    assert len(model.received_messages) == 1
