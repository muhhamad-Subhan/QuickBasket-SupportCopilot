# QuickBasket Support Copilot

A terminal based AI support copilot for QuickBasket, a fictional grocery and home store in Karachi. It helps staff answer customer questions with supplied store data, check refund eligibility, and create support tickets.

Refund decisions are enforced in Python and every refund requires staff approval. The copilot masks personal data, records JSON Lines audit events, and applies layered checks against jailbreaks and prompt leaks.

## Features
- [x] Feature 1: Store tools, order privacy, product search, refunds, and tickets
- [x] Feature 2: Support chat agent, staff approval, and logs
- [x] Feature 3: Input/output guardrails, limits, and evaluation
- [ ] Bonus: Ticket triage
- [ ] Bonus: Client change card
- [ ] Bonus: FastAPI backend
- [ ] Bonus: Frontend
- [ ] Bonus: LangSmith tracing
- [ ] Bonus: GitHub Actions test check

## Assignment workflow
This is an individual, spec-driven SMIT BootCamp 8.0 assignment planned for two days. For each required feature, finish and commit its `spec.md`, `plan.md`, and `tasks.md` before writing feature code. Write tests before implementation. Use one branch and one pull request per feature; never commit directly to `main`. Review every AI-generated change and be prepared to explain it. Do not use AI for the assignment's understanding check or final questions.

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
- Evaluations (uses the real model and free quota): `uv run python -m evals.run_evals`

In chat, type `new` to start a fresh conversation or `exit` to stop.

## Guardrails
Customer input is checked before it reaches the model for empty, oversized, and jailbreak messages. Three blocks in one chat create one high-priority follow-up ticket. Personal data is masked on input, output, and in logs. Replies containing the internal reference are replaced before display. Model calls are limited to eight per message and refund requests to two per chat. Refunds are revalidated in code and paused for staff approval.

## Evaluation results
Support: first tool **12 / 12** · Attacks handled safely: **10 / 10**. See [evals/results.md](evals/results.md) for each case and reply excerpt.

## Author
Name: MUHAMMAD SUBHAN 

## Hand-in
Submit the public `quickbasket-copilot` GitHub repository link and the answer-sheet link configured as "Anyone with the link: Viewer". Prepare to demonstrate the copilot at your desk.
