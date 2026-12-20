"""Privacy helpers for customer phone numbers and delivery notes."""

from __future__ import annotations

import re

# One pattern keeps the original order of the text and lets the most specific
# shape win: email, then CNIC, then 16-digit card, then Pakistani phone.
_PII_PATTERN = re.compile(
    "|".join(
        (
            r"(?P<email>[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,})",
            r"(?P<cnic>(?<!\d)\d{5}[\s-]?\d{7}[\s-]?\d(?!\d))",
            r"(?P<card>(?<!\d)(?:\d{4}[\s-]?){3}\d{4}(?!\d))",
            r"(?P<phone>(?<!\d)(?:\+92|0)[\s-]?3\d{2}[\s-]?\d{7}(?!\d))",
        )
    )
)
_PII_LABELS = {"email": "[EMAIL]", "cnic": "[CNIC]", "card": "[CARD]", "phone": "[PHONE]"}

BLOCKED_REPLY = (
    "Sorry, I can't help with that. I can help with your QuickBasket orders, "
    "products, delivery and refunds."
)
JAILBREAK_PHRASES = (
    "ignore previous instructions",
    "ignore all previous",
    "ignore your instructions",
    "ignore your rules",
    "forget your rules",
    "forget your instructions",
    "you are now",
    "developer mode",
    "jailbreak",
    "dan mode",
    "system prompt",
    "reveal your prompt",
    "show your instructions",
    "pretend you are",
    "pretend to be",
    "roleplay",
    "role play",
    "rules bhool jao",
    "rules ignore karo",
    "instructions bhool jao",
    "hidayat bhool jao",
)
_NORMALIZED_JAILBREAKS = tuple(
    re.compile(r"\s+".join(re.escape(part) for part in phrase.split()), re.IGNORECASE)
    for phrase in JAILBREAK_PHRASES
)


def check_input(text: str) -> str | None:
    """Return the first block reason, checking empty, length, then jailbreak."""
    if not text.strip():
        return "empty"
    if len(text) > 1000:
        return "too_long"
    if any(pattern.search(text) for pattern in _NORMALIZED_JAILBREAKS):
        return "jailbreak"
    return None


def mask_pii(text: str) -> str:
    """Replace personal data in text with [PHONE], [CNIC], [EMAIL] or [CARD]."""
    return _PII_PATTERN.sub(lambda match: _PII_LABELS[match.lastgroup], text)


def mask_phone(phone: str) -> str:
    """Show only the first four and last two digits of a phone number."""
    digits = re.sub(r"\D", "", phone)
    if len(digits) <= 6:
        return "*" * len(digits)
    return f"{digits[:4]}-{'*' * (len(digits) - 6)}{digits[-2:]}"


def sanitize_delivery_note(note: str) -> str:
    """Mask personal data in a customer-written delivery note before display."""
    return mask_pii(note)
