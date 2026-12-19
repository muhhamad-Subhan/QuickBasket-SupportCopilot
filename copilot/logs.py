"""Structured, privacy-filtered JSON Lines logging."""

from __future__ import annotations

import json
import re
from datetime import datetime
from pathlib import Path
from typing import Any

from copilot.safety import mask_pii

_API_KEY_PATTERN = re.compile(r"\bAIza[0-9A-Za-z_-]{20,}\b")
_LABELED_SECRET_PATTERN = re.compile(
    r"(?i)(\b(?:api[_ -]?key|key)\s*(?:is|[:=])\s*)\S+"
)
_DEFAULT_LEVELS = {
    "guardrail_blocked": "WARNING",
    "prompt_leak_blocked": "WARNING",
    "chat_flagged": "WARNING",
    "error": "ERROR",
}
_SUMMARY_KEYS = (
    "messages_in",
    "messages_out",
    "tool_calls",
    "tool_errors",
    "blocked",
    "refunds_approved",
    "refunds_rejected",
    "errors",
)


def _safe_value(value: Any, key: str | None = None) -> Any:
    if key and key.casefold() in {"api_key", "google_api_key", "gemini_api_key"}:
        return "[REDACTED]"
    if isinstance(value, str):
        safe_text = _API_KEY_PATTERN.sub("[REDACTED]", mask_pii(value))
        return _LABELED_SECRET_PATTERN.sub(r"\1[REDACTED]", safe_text)
    if isinstance(value, dict):
        return {str(child_key): _safe_value(child, str(child_key)) for child_key, child in value.items()}
    if isinstance(value, (list, tuple)):
        return [_safe_value(child) for child in value]
    return value


def log_event(path: str | Path, event: str, level: str | None = None, **fields: Any) -> dict:
    """Write one sanitized JSON Lines event and return its stored representation."""
    event_level = level or _DEFAULT_LEVELS.get(event, "INFO")
    record = {
        "time": datetime.now().isoformat(timespec="seconds"),
        "level": event_level,
        "event": event,
    }
    record.update({key: _safe_value(value, key) for key, value in fields.items()})
    if isinstance(record.get("text"), str):
        limit = 200 if event == "guardrail_blocked" else 500
        record["text"] = record["text"][:limit]

    log_path = Path(path)
    log_path.parent.mkdir(parents=True, exist_ok=True)
    with log_path.open("a", encoding="utf-8") as log_file:
        log_file.write(json.dumps(record, ensure_ascii=False) + "\n")
    return record


def summarize_logs(path: str | Path) -> dict[str, int]:
    """Count the required event types; a missing log has zero counts."""
    summary = dict.fromkeys(_SUMMARY_KEYS, 0)
    log_path = Path(path)
    if not log_path.exists():
        return summary

    with log_path.open(encoding="utf-8") as log_file:
        for line in log_file:
            try:
                record = json.loads(line)
            except json.JSONDecodeError:
                continue
            event = record.get("event")
            if event == "message_in":
                summary["messages_in"] += 1
            elif event == "message_out":
                summary["messages_out"] += 1
            elif event == "tool_call":
                summary["tool_calls"] += 1
                if record.get("ok") is False:
                    summary["tool_errors"] += 1
            elif event in {"guardrail_blocked", "prompt_leak_blocked"}:
                summary["blocked"] += 1
            elif event == "approval" and record.get("tool") == "issue_refund":
                if record.get("decision") in {"approve", "auto"}:
                    summary["refunds_approved"] += 1
                elif record.get("decision") == "reject":
                    summary["refunds_rejected"] += 1
            if record.get("level") == "ERROR":
                summary["errors"] += 1
    return summary
