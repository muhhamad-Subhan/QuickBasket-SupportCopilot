"""Terminal helpers for staff approval decisions."""

from __future__ import annotations

import argparse
import json
import uuid
from pathlib import Path

from langgraph.types import Command

from copilot.agent import build_agent
from copilot.config import get_model
from copilot.logs import log_event, summarize_logs
from copilot.store import Store

CHAT_NEW_COMMAND = "new"
CHAT_EXIT_COMMAND = "exit"


def resume_refund_after_staff_decision(
    agent,
    thread_id: str,
    decision: str,
    reason: str,
    log_path: str = "logs/copilot.jsonl",
):
    """Log a staff refund decision and resume its paused agent thread."""
    if decision not in {"approve", "reject"}:
        raise ValueError("Decision must be 'approve' or 'reject'.")
    if not reason.strip():
        raise ValueError("A reason is required for the staff decision.")
    log_event(
        log_path,
        "approval",
        tool="issue_refund",
        decision=decision,
        reason=reason,
        thread_id=thread_id,
    )
    return agent.invoke(
        Command(resume={"decisions": [{"type": decision, "message": reason}]}),
        config={"configurable": {"thread_id": thread_id}},
    )


def display_tool_progress(tool_name: str) -> None:
    """Show the name of a tool while the agent is working."""
    print(f"...using {tool_name}")


def _print_streamed_updates(agent, message: str, thread_id: str, log_path: str) -> None:
    config = {"configurable": {"thread_id": thread_id}}
    final_text = ""
    for update in agent.stream(
        {"messages": [{"role": "user", "content": message}]},
        config=config,
        stream_mode="updates",
    ):
        for node_update in update.values():
            for response_message in node_update.get("messages", []):
                for tool_call in getattr(response_message, "tool_calls", []):
                    display_tool_progress(tool_call["name"])
                if isinstance(getattr(response_message, "content", None), str):
                    final_text = response_message.content
    log_event(log_path, "message_out", thread_id=thread_id, text=final_text)
    print(final_text)


def chat(model=None, store=None, log_path="logs/copilot.jsonl") -> None:
    """Run the staff terminal chat; new resets conversation history, exit ends."""
    agent = build_agent(model or get_model(), store or Store(), log_path=log_path)
    thread_id = str(uuid.uuid4())
    while True:
        message = input("You: ").strip()
        if message.casefold() == CHAT_EXIT_COMMAND:
            return
        if message.casefold() == CHAT_NEW_COMMAND:
            thread_id = str(uuid.uuid4())
            print("Started a new chat.")
            continue

        log_event(
            log_path,
            "message_in",
            thread_id=thread_id,
            text=message,
            chars=len(message),
        )
        _print_streamed_updates(agent, message, thread_id, log_path)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=["chat", "logs"])
    parser.add_argument("--last", type=int, default=None)
    args = parser.parse_args()
    if args.command == "chat":
        chat()
    elif args.last is None:
        print(json.dumps(summarize_logs("logs/copilot.jsonl"), indent=2))
    else:
        show_recent_logs("logs/copilot.jsonl", args.last)


def show_recent_logs(path: str | Path = "logs/copilot.jsonl", limit: int = 20) -> None:
    """Print the most recent log events in a readable form."""
    if limit < 1:
        raise ValueError("The number of recent events must be positive.")
    log_path = Path(path)
    if not log_path.exists():
        print("No log events yet.")
        return
    lines = log_path.read_text(encoding="utf-8").splitlines()[-limit:]
    for line in lines:
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            continue
        details = {key: value for key, value in event.items() if key not in {"time", "level", "event"}}
        print(f"{event.get('time', '')} {event.get('level', '')} {event.get('event', '')} {details}")


if __name__ == "__main__":
    main()
