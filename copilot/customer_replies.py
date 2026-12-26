"""Format customer help answers using the supplied help search."""

from __future__ import annotations

import re
from typing import Any

_API_KEY_PATTERN = re.compile(r"\bAIza[0-9A-Za-z_-]{20,}\b")
_LABELED_SECRET_PATTERN = re.compile(
    r"(?i)(\b(?:api[_ -]?key|key)\s*(?:is|[:=])\s*)\S+"
)
_PARTIAL_API_KEY_PATTERN = re.compile(r"\bAIza[0-9A-Za-z_-]{0,80}$")
_PARTIAL_LABELED_SECRET_PATTERN = re.compile(
    r"(?i)\b(?:api[_ -]?key|key)\s*(?:is|[:=])\s*\S*$"
)


def _safe_customer_text(text: str) -> str:
    """Remove provider keys and plainly labeled secrets before display."""
    text = _API_KEY_PATTERN.sub("[REDACTED]", text)
    return _LABELED_SECRET_PATTERN.sub(r"\1[REDACTED]", text)


def safe_stream_text(text: str, *, final: bool = False) -> str:
    """Return the stable safe stream prefix, holding incomplete secret tokens."""
    if final:
        return _safe_customer_text(text)
    starts = [
        match.start()
        for pattern in (_PARTIAL_API_KEY_PATTERN, _PARTIAL_LABELED_SECRET_PATTERN)
        if (match := pattern.search(text)) is not None
    ]
    safe_prefix = text[:min(starts)] if starts else text
    return _safe_customer_text(safe_prefix)


def visible_text(content: Any) -> str:
    """Extract text from a model's string or text blocks."""
    if isinstance(content, str):
        return _safe_customer_text(content)
    if isinstance(content, list):
        return ''.join(visible_text(item) for item in content)
    if isinstance(content, dict):
        return ''.join(visible_text(content[key]) for key in ('text', 'parts', 'content') if key in content)
    return ''


def chat_response(reply: str, sources: list[str] | None = None, ticket: dict | None = None) -> dict:
    """Return the common response shape for a customer reply."""
    return {'reply': reply, 'sources': list(sources or []), 'ticket': ticket}


def answer_help_question(question: str, search, model) -> dict:
    """Answer a policy question from help passages using the supplied model."""
    result = search.search(question)
    if result.get('error') or not result.get('found') or not result.get('results'):
        return chat_response("Sorry, I couldn't find an answer in the help center. I can help you create a support ticket.")

    passages = result['results']
    sources = list(dict.fromkeys(item['source'] for item in passages))
    context = '\n\n'.join(f"{item['source']}\n{item['text']}" for item in passages)
    response = model.invoke([
        {'role': 'system', 'content': 'Answer the customer using the help passages. Reply in the language of the question, including Roman Urdu when appropriate. If the passages do not answer the question, say so and offer a support ticket.'},
        {'role': 'user', 'content': f'Question: {question}\n\nHelp passages:\n{context}'},
    ])
    return chat_response(visible_text(response.content), sources)
