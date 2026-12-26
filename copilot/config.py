"""Environment-backed model and store date configuration."""

from __future__ import annotations

import os
import sys
from datetime import date

from dotenv import load_dotenv
from langchain.chat_models import init_chat_model
from langchain_core.rate_limiters import InMemoryRateLimiter


def _load_settings() -> None:
    """Load local overrides before defaults without replacing environment variables."""
    load_dotenv(".env.local")
    load_dotenv()


def _settings() -> tuple[str, str, int]:
    _load_settings()
    api_key = os.getenv("GOOGLE_API_KEY", "").strip()
    model_name = os.getenv("MODEL", "").strip()
    if not api_key:
        raise ValueError("GOOGLE_API_KEY is missing. Add it to your local .env file.")
    if not model_name:
        raise ValueError("MODEL is missing. Set it in your local .env file.")
    try:
        requests_per_minute = int(os.getenv("REQUESTS_PER_MINUTE", "6"))
    except ValueError as error:
        raise ValueError("REQUESTS_PER_MINUTE must be a positive integer.") from error
    if requests_per_minute <= 0:
        raise ValueError("REQUESTS_PER_MINUTE must be a positive integer.")
    return api_key, model_name, requests_per_minute


def get_model():
    """Create the configured chat model with retries and a request rate limit."""
    api_key, model_name, requests_per_minute = _settings()
    rate_limiter = InMemoryRateLimiter(
        requests_per_second=requests_per_minute / 60,
        check_every_n_seconds=0.1,
        max_bucket_size=1,
    )
    try:
        return init_chat_model(
            model_name,
            google_api_key=api_key,
            max_retries=2,
            rate_limiter=rate_limiter,
            request_timeout=45,
        )
    except Exception as error:
        raise RuntimeError(
            "Could not initialize the configured model. Check MODEL and the installed provider package."
        ) from error


def store_today() -> str:
    """Return the configured store date as YYYY-MM-DD."""
    _load_settings()
    configured_date = os.getenv("STORE_TODAY", "2026-12-21").strip()
    try:
        return date.fromisoformat(configured_date).isoformat()
    except ValueError as error:
        raise ValueError("STORE_TODAY must be a valid date in YYYY-MM-DD format.") from error


def get_embeddings():
    """Create the configured Google embedding model."""
    from langchain_google_genai import GoogleGenerativeAIEmbeddings

    _load_settings()
    key = os.getenv('GOOGLE_API_KEY', '').strip()
    if not key:
        raise ValueError('GOOGLE_API_KEY is missing. Add it to your local .env file.')
    dimension = int(os.getenv('EMBEDDING_DIM', '768'))
    if dimension <= 0:
        raise ValueError('EMBEDDING_DIM must be positive.')
    return GoogleGenerativeAIEmbeddings(
        model=os.getenv('EMBEDDING_MODEL', 'gemini-embedding-001'),
        google_api_key=key,
        output_dimensionality=dimension,
    )


def get_vector_client():
    """Connect to the configured Qdrant destination."""
    from qdrant_client import QdrantClient

    _load_settings()
    url = os.getenv('QDRANT_URL', '').strip()
    if url:
        return QdrantClient(url=url, api_key=os.getenv('QDRANT_API_KEY') or None)
    return QdrantClient(path=os.getenv('QDRANT_PATH', 'qdrant_data'))


def rag_check() -> None:
    """Check the embedding dimension and vector connection."""
    vector = get_embeddings().embed_query('QuickBasket help check')
    client = get_vector_client()
    try:
        client.get_collections()
        print(f'Embedding length: {len(vector)}')
        print('Qdrant OK')
    finally:
        client.close()


def main() -> None:
    """Make one real model call to verify local configuration."""
    try:
        response = get_model().invoke("Reply with: QuickBasket model connection works.")
    except Exception as error:
        raise SystemExit(f"Model check failed: {error}") from error
    print(response.content)


if __name__ == "__main__":
    if sys.argv[1:] == ['rag']:
        try:
            rag_check()
        except Exception as error:
            raise SystemExit(f'RAG check failed: {error}') from error
    else:
        main()
