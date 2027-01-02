"""Vercel ASGI entry point for the QuickBasket demo."""

import os
import tempfile
from pathlib import Path

from copilot import config
from copilot.api import create_app
from copilot.knowledge import HelpSearch, bundled_client

# Function instances have writable temporary storage but no shared filesystem.
temp_dir = Path(tempfile.gettempdir())
os.environ.setdefault("DB_PATH", str(temp_dir / "quickbasket.db"))
collection = os.getenv("QDRANT_COLLECTION", "quickbasket_help")
client = (
    config.get_vector_client()
    if os.getenv("QDRANT_URL", "").strip()
    else bundled_client(collection)
)
search = HelpSearch(client, config.get_embeddings(), collection=collection, min_score=float(os.getenv("MIN_SCORE", "0.70")))
app = create_app(
    search=search,
    log_path=os.getenv("LOG_PATH", str(temp_dir / "quickbasket.jsonl")),
)
