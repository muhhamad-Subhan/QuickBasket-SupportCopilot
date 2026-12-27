"""Vercel ASGI entry point for the QuickBasket demo."""

from __future__ import annotations

import os

from copilot.api import create_app


if not os.getenv("QDRANT_URL", "").strip():
    raise RuntimeError(
        "Vercel deployment requires QDRANT_URL for a hosted Qdrant collection."
    )

if not os.getenv("DB_PATH", "").strip():
    raise RuntimeError(
        "Set DB_PATH in Vercel. Use /tmp/quickbasket.db for a non-persistent demo; "
        "the app currently requires a separate persistent database for durable accounts and orders."
    )

app = create_app(log_path=os.getenv("LOG_PATH", "/tmp/quickbasket.jsonl"))
