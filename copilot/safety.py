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
