"""Terminal helpers for staff approval decisions."""

from __future__ import annotations

import argparse
import json
import os
import uuid
from pathlib import Path

from langchain_core.messages import AIMessage
from langgraph.types import Command

from copilot.agent import build_agent
from copilot.config import get_model
from copilot.logs import log_event, summarize_logs
from copilot.store import Store
from copilot.tickets import TicketDesk, approve_refund_ticket, reject_refund_ticket

CHAT_NEW_COMMAND = "new"
CHAT_EXIT_COMMAND = "exit"


def _visible_text(content) -> str:
    """Extract customer-visible text from plain strings or provider content blocks."""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "".join(_visible_text(item) for item in content)
    if isinstance(content, dict):
        return "".join(
            _visible_text(value)
            for key, value in content.items()
            if key in {"text", "parts", "content"}
        )
    return ""


def resume_refund_after_staff_decision(
    agent,
    thread_id: str,
    decision: str,
    reason: str,
    log_path: str = "logs/copilot.jsonl",
):
    """Log a staff refund decision and resume its paused agent thread."""
    return resume_refund_requests_after_staff_decisions(
        agent,
        thread_id,
        [{"type": decision, "message": reason}],
        log_path,
    )


def resume_refund_requests_after_staff_decisions(
    agent,
    thread_id: str,
    decisions: list[dict[str, str]],
    log_path: str = "logs/copilot.jsonl",
):
    """Log and resume one batched human decision per pending refund request."""
    if not decisions:
        raise ValueError("At least one staff decision is required.")
    for decision in decisions:
        if decision.get("type") not in {"approve", "reject"}:
            raise ValueError("Each decision must be 'approve' or 'reject'.")
        reason = decision.get("message", "")
        if not reason.strip():
            raise ValueError("A reason is required for every staff decision.")
        log_event(
            log_path,
            "approval",
            tool="issue_refund",
            decision=decision["type"],
            reason=reason,
            thread_id=thread_id,
        )
    return agent.invoke(
        Command(resume={"decisions": decisions}),
        config={"configurable": {"thread_id": thread_id}},
    )


def display_tool_progress(tool_name: str) -> None:
    """Show the name of a tool while the agent is working."""
    print(f"...using {tool_name}")


def _print_streamed_updates(agent, message: str, thread_id: str, log_path: str) -> None:
    config = {"configurable": {"thread_id": thread_id}}
    final_text = ""
    pending_approval = None
    for update in agent.stream(
        {"messages": [{"role": "user", "content": message}]},
        config=config,
        stream_mode="updates",
    ):
        if "__interrupt__" in update:
            interrupts = update["__interrupt__"]
            if interrupts:
                pending_approval = getattr(interrupts[0], "value", interrupts[0])
                if hasattr(pending_approval, "model_dump"):
                    pending_approval = pending_approval.model_dump()
        for node_update in update.values():
            if not isinstance(node_update, dict):
                continue
            for response_message in node_update.get("messages", []):
                for tool_call in getattr(response_message, "tool_calls", []):
                    display_tool_progress(tool_call["name"])
                message_text = _visible_text(getattr(response_message, "content", None))
                if message_text:
                    final_text = message_text

    if pending_approval is not None:
        action_requests = (
            pending_approval.get("action_requests", [])
            if isinstance(pending_approval, dict)
            else []
        )
        decisions = []
        for action in action_requests:
            print(
                "Refund approval requested: "
                f"{action.get('name', 'issue_refund')} "
                f"{json.dumps(action.get('args', {}), ensure_ascii=False)}"
            )
            while True:
                decision = input("Staff decision (approve/reject): ").strip().casefold()
                if decision in {"approve", "reject"}:
                    break
                print("Enter approve or reject.")
            reason = input("Reason: ").strip()
            while not reason:
                print("A reason is required.")
                reason = input("Reason: ").strip()
            decisions.append({"type": decision, "message": reason})
        if not decisions:
            raise RuntimeError("Refund approval was interrupted without an action to review.")
        resumed = resume_refund_requests_after_staff_decisions(
            agent, thread_id, decisions, log_path
        )
        final_text = next(
            (
                item.content
                for item in reversed(resumed.get("messages", []))
                if isinstance(item, AIMessage)
                and _visible_text(item.content)
                and not getattr(item, "tool_calls", [])
            ),
            "I couldn't complete that request. Please try again or create a support ticket.",
        )
        final_text = _visible_text(final_text)

    log_event(log_path, "message_out", thread_id=thread_id, text=final_text)
    print(final_text)


def chat(model=None, store=None, log_path="logs/copilot.jsonl") -> None:
    """Run the staff terminal chat; new resets conversation history, exit ends."""
    agent = build_agent(model or get_model(), store or Store(), log_path=log_path)
    thread_id = str(uuid.uuid4())
    while True:
        message = input("You: ")
        command = message.strip().casefold()
        if command == CHAT_EXIT_COMMAND:
            return
        if command == CHAT_NEW_COMMAND:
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


def staff_command(arguments: list[str], store=None, desk=None, log_path: str = "logs/copilot.jsonl") -> None:
    """Run one staff desk command and print its result."""
    from copilot.config import _load_settings

    _load_settings()
    db_path = os.getenv("DB_PATH") or "db/quickbasket.db"
    store = store if store is not None else Store(db_path=db_path)
    desk = desk if desk is not None else TicketDesk(db_path)

    if not arguments:
        print("Usage: staff tickets|ticket|reply|status|approve|reject")
        return
    action, *rest = arguments
    required = {"ticket": 1, "reply": 2, "status": 2, "approve": 1, "reject": 2}
    if action in required and len(rest) < required[action]:
        print("Missing arguments.")
        return

    if action == "tickets":
        for ticket in desk.open_tickets():
            print(
                f"{ticket['ticket_id']} {ticket['priority']} {ticket['status']} "
                f"{ticket['summary']}"
            )
    elif action == "ticket":
        ticket = desk.get(rest[0])
        print(json.dumps(ticket, indent=2, ensure_ascii=False) if ticket else "Ticket not found.")
    elif action == "reply":
        result = desk.reply(rest[0], rest[1])
        if result.get("ok"):
            log_event(log_path, "ticket_updated", ticket_id=rest[0], status=result["status"])
        print(result)
    elif action == "status":
        result = desk.set_status(rest[0], rest[1])
        if result.get("ok"):
            log_event(log_path, "ticket_updated", ticket_id=rest[0], status=rest[1])
        print(result)
    elif action == "approve":
        result = approve_refund_ticket(desk, store, rest[0])
        if result.get("ok"):
            log_event(
                log_path,
                "refund_paid",
                refund_id=result["refund_id"],
                amount=result["amount"],
            )
        print(result)
    elif action == "reject":
        result = reject_refund_ticket(desk, rest[0], " ".join(rest[1:]))
        print(result)
    else:
        print("Unknown staff command.")


def staff_main(arguments: list[str]) -> None:
    """Parse and run the staff desk commands."""
    parser = argparse.ArgumentParser(prog="copilot.cli staff")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("tickets")
    for name in ("ticket", "reply", "status", "approve", "reject"):
        command = commands.add_parser(name)
        command.add_argument("ticket_id")
        if name in ("reply", "status", "reject"):
            command.add_argument("text")
    args = parser.parse_args(arguments)
    rest = []
    if getattr(args, "ticket_id", None):
        rest.append(args.ticket_id)
    if getattr(args, "text", None):
        rest.append(args.text)
    staff_command([args.command, *rest])


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=["chat", "logs", "rebuild-index", "staff"])
    parser.add_argument("rest", nargs="*")
    parser.add_argument("--last", type=int, default=None)
    args = parser.parse_args()
    if args.command == "rebuild-index":
        from copilot.config import get_embeddings, get_vector_client
        from copilot.knowledge import build_index

        client = get_vector_client()
        try:
            counts = build_index(client, get_embeddings(),
                                 collection=os.getenv('QDRANT_COLLECTION', 'quickbasket_help'))
            print(f"Indexed {counts['pages']} pages and {counts['chunks']} chunks.")
        finally:
            client.close()
    elif args.command == "chat":
        chat()
    elif args.command == "staff":
        staff_command(args.rest)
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
