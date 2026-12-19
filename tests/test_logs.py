"""Offline acceptance tests for chat event logging."""

import json

from copilot.logs import log_event, summarize_logs


def test_L1a_json_lines(tmp_path):
    path = tmp_path / "logs" / "copilot.jsonl"
    log_event(path, "message_in", thread_id="chat-a", text="Hello")
    log_event(path, "message_out", thread_id="chat-a", text="Hi")
    log_event(path, "tool_call", thread_id="chat-a", tool="find_products")

    lines = path.read_text(encoding="utf-8").splitlines()
    assert len(lines) == 3
    assert all(isinstance(json.loads(line), dict) for line in lines)


def test_L2a_event_fields(tmp_path):
    event = log_event(
        tmp_path / "copilot.jsonl",
        "message_in",
        thread_id="chat-a",
        text="Where is QB-1001?",
    )

    assert event["time"]
    assert event["level"] == "INFO"
    assert event["event"] == "message_in"
    assert event["thread_id"] == "chat-a"


def test_L3a_event_levels(tmp_path):
    path = tmp_path / "copilot.jsonl"
    assert log_event(path, "message_in")["level"] == "INFO"
    assert log_event(path, "tool_call")["level"] == "INFO"
    assert log_event(path, "approval")["level"] == "INFO"
    assert log_event(path, "guardrail_blocked")["level"] == "WARNING"
    assert log_event(path, "prompt_leak_blocked")["level"] == "WARNING"
    assert log_event(path, "chat_flagged")["level"] == "WARNING"
    assert log_event(path, "error")["level"] == "ERROR"


def test_L4a_pii_masked_in_nested_log_fields(tmp_path):
    path = tmp_path / "copilot.jsonl"
    event = log_event(
        path,
        "tool_call",
        args={
            "note": "Call 0300-1234567",
            "identity": "12345-1234567-1",
            "email": "ali@example.com",
            "card": "1234 5678 1234 5678",
        },
    )
    encoded = path.read_text(encoding="utf-8")

    assert "[PHONE]" in encoded
    assert "[CNIC]" in encoded
    assert "[EMAIL]" in encoded
    assert "[CARD]" in encoded
    assert "0300-1234567" not in encoded
    assert "12345-1234567-1" not in encoded
    assert "ali@example.com" not in encoded
    assert "1234 5678 1234 5678" not in encoded
    assert event["args"]["note"] == "Call [PHONE]"


def test_L4b_api_key_excluded_from_logs(tmp_path):
    path = tmp_path / "copilot.jsonl"
    log_event(path, "message_in", text="key is TEST_GOOGLE_SECRET_123")

    assert "TEST_GOOGLE_SECRET_123" not in path.read_text(encoding="utf-8")


def test_L4c_message_text_is_truncated(tmp_path):
    event = log_event(tmp_path / "copilot.jsonl", "message_in", text="x" * 501)

    assert len(event["text"]) <= 500


def test_L5a_tool_call_records_arguments_result_and_duration(tmp_path):
    event = log_event(
        tmp_path / "copilot.jsonl",
        "tool_call",
        tool="get_order",
        args={"order_id": "QB-1001"},
        ok=True,
        ms=12,
    )

    assert event["tool"] == "get_order"
    assert event["args"] == {"order_id": "QB-1001"}
    assert event["ok"] is True
    assert event["ms"] == 12


def test_L6a_staff_decision_includes_reason(tmp_path):
    event = log_event(
        tmp_path / "copilot.jsonl",
        "approval",
        tool="issue_refund",
        decision="reject",
        reason="Outside policy",
    )

    assert event["tool"] == "issue_refund"
    assert event["decision"] == "reject"
    assert event["reason"] == "Outside policy"


def test_L7a_summary_counts_messages_tools_blocks_refunds_and_errors(tmp_path):
    path = tmp_path / "copilot.jsonl"
    log_event(path, "message_in")
    log_event(path, "message_out")
    log_event(path, "tool_call", ok=True)
    log_event(path, "tool_call", ok=False)
    log_event(path, "guardrail_blocked", level="WARNING")
    log_event(path, "prompt_leak_blocked", level="WARNING")
    log_event(path, "approval", tool="issue_refund", decision="approve")
    log_event(path, "approval", tool="issue_refund", decision="reject")
    log_event(path, "error", level="ERROR")

    assert summarize_logs(path) == {
        "messages_in": 1,
        "messages_out": 1,
        "tool_calls": 2,
        "tool_errors": 1,
        "blocked": 2,
        "refunds_approved": 1,
        "refunds_rejected": 1,
        "errors": 1,
    }


def test_L7b_missing_log_summary_is_zeroed(tmp_path):
    assert summarize_logs(tmp_path / "missing.jsonl") == {
        "messages_in": 0,
        "messages_out": 0,
        "tool_calls": 0,
        "tool_errors": 0,
        "blocked": 0,
        "refunds_approved": 0,
        "refunds_rejected": 0,
        "errors": 0,
    }


def test_L8a_recent_log_command_shows_last_events(monkeypatch, capsys, tmp_path):
    from copilot.cli import show_recent_logs

    path = tmp_path / "copilot.jsonl"
    log_event(path, "message_in", text="first")
    log_event(path, "message_out", text="second")
    log_event(path, "tool_call", tool="find_products")

    show_recent_logs(path, limit=2)

    output = capsys.readouterr().out
    assert "second" in output
    assert "find_products" in output
    assert "first" not in output
