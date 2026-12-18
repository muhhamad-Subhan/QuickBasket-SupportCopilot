"""Environment-backed model and store date configuration."""

from __future__ import annotations

import os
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


def main() -> None:
    """Make one real model call to verify local configuration."""
    try:
        response = get_model().invoke("Reply with: QuickBasket model connection works.")
    except Exception as error:
        raise SystemExit(f"Model check failed: {error}") from error
    print(response.content)


if __name__ == "__main__":
    main()
