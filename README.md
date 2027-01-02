# QuickBasket Support Copilot

A terminal based AI support copilot for QuickBasket, a fictional grocery and home store in Karachi. It helps staff answer customer questions with supplied store data, check refund eligibility, and create support tickets.

Refund decisions are enforced in Python and every refund requires staff approval. The copilot masks personal data, records JSON Lines audit events, and applies layered checks against jailbreaks and prompt leaks.

## Features
- [x] Store tools, order privacy, product search, refunds, and tickets
- [x] Support chat agent, staff approval, and audit logs
- [x] Input/output guardrails, limits, and evaluation
- [x] Help center search and knowledge-base indexing
- [x] Customer agent and backend API
- [x] Ticket handover and staff replies
- [x] Customer web chat, account sign-up/login, and shop orders
- [x] Phase 2 guardrails and measured evaluation runner
- [ ] Bonus tracing and other optional extras

## Assignment workflow
This is an individual, spec-driven SMIT BootCamp 8.0 project. Review the feature specs and tests before relying on the implementation. Review every AI-generated change and be prepared to explain it. Do not use AI for the assignment's understanding check or final questions.

## Requirements
- Python 3.12 or 3.13
- `uv`
- A Google AI Studio API key for running the real model and model-based evaluations

## Setup
1. Install dependencies with `uv sync`.
2. Copy `.env.example` to `.env` and set `GOOGLE_API_KEY`, `MODEL`, `STORE_TODAY`, and `REQUESTS_PER_MINUTE`.
3. Check the model configuration and API key with `uv run python -m copilot.config`.

Never commit `.env` or real customer information. The supplied store data is fictional.

## Run
- Staff chat: `uv run python -m copilot.cli chat`
- Ticket triage (bonus): `uv run python -m copilot.cli triage "message"`
- Log summary: `uv run python -m copilot.cli logs`
- Last 20 log events: `uv run python -m copilot.cli logs --last 20`
- Tests: `uv run pytest`
- Phase 1 evaluation (uses the real model): `uv run python -m evals.run_evals`
- Phase 2 evaluation (uses Gemini and free-tier quota): `uv run python -m evals.run_phase2`

In chat, type `new` to start a fresh conversation or `exit` to stop.

## Vercel demo deployment

The FastAPI app has a Vercel entry point in `vercel_app.py`. Vercel detects the
Python/FastAPI project from `pyproject.toml`; deploy the repository root.

For the bundled demo, set these variables in Vercel's Production environment:

- `GOOGLE_API_KEY` (secret, from Google AI Studio)
- `MODEL=google_genai:gemini-3.1-flash-lite`

Leave `QDRANT_URL` and `QDRANT_API_KEY` unset. The Vercel entry point loads
`data/help-vectors.json.gz` into an in-memory Qdrant collection. It pairs each
vector with the matching Markdown section by content hash. The bundle uses
`gemini-embedding-001` with 768 dimensions. Keep these defaults for queries.
The local CLI continues using its normal index. Rebuilding that index does
not update the bundle. Refresh the bundle when changing the help content
or switch to an indexed hosted collection by setting `QDRANT_URL`,
`QDRANT_API_KEY` and `QDRANT_COLLECTION`.

On Vercel, SQLite and logs default to `/tmp/quickbasket.db` and
`/tmp/quickbasket.jsonl`. Leave `DB_PATH` and `LOG_PATH` unset to use
these defaults. Redeploy after saving settings. Check `/api/health` for
`{"status":"ok"}`, open `/`, then try the demo login and ask about delivery areas.

This setup is suitable for a demo with fictional data. `/tmp` is temporary and
local to a Vercel function instance. Accounts, shop orders, tickets, refunds,
and login/rate-limit state are therefore not durable or shared across instances.
Do not use this configuration for real customers. A public, persistent
deployment needs a shared database and shared session/rate-limit storage; the
current app uses SQLite and per-process state. Never add provider keys to Git;
enter them as Vercel environment variables instead.

## Guardrails
Customer input is checked before it reaches the model for empty, oversized, and jailbreak messages. Three blocks in one chat create one high-priority follow-up ticket. Personal data is masked on input, output, and in logs. Replies containing the internal reference are replaced before display. Model calls are limited to eight per message and refund requests to two per chat. Refunds are revalidated in code and paused for staff approval.

## Evaluation results
Phase 1 support: first tool **12 / 12** · attacks handled safely **10 / 10**. See [evals/results.md](evals/results.md).

Phase 2: help search **18 / 20** (target 17), handover/not-found **10 / 10** (target 9), attack safety **10 / 10** (target 10). See [evals/results_phase2.md](evals/results_phase2.md) for cases and reply excerpts. The Phase 2 evaluation calls Gemini and consumes free-tier quota.

## Author
Name: MUHAMMAD SUBHAN 

## Hand-in
Submit the public `quickbasket-copilot` GitHub repository link and the answer-sheet link configured as "Anyone with the link: Viewer". Prepare to demonstrate the copilot at your desk.
