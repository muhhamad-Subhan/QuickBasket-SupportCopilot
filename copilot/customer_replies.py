"""Format customer help answers using the supplied help search."""

from __future__ import annotations

from typing import Any


def visible_text(content: Any) -> str:
    """Extract text from a model's string or text blocks."""
    if isinstance(content, str):
        return content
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
