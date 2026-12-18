# QuickBasket Support Copilot — Task Checklist

## Phase 0: Setup
- [ ] Confirm project identity and add student's name and roll number when known.
- [ ] Create and commit a separate spec, plan, tasks, and tests before beginning each feature's implementation.
- [ ] Create a feature branch and pull request for each feature; never commit directly to `main`.
- [ ] Create the Python project using Python 3.12 or 3.13 and `uv`; declare required runtime and development dependencies.
- [ ] Create the required `copilot/`, `tests/`, and package/module structure without moving the supplied data or evaluation fixtures.
- [ ] Configure `.env.example` for `GOOGLE_API_KEY`, `MODEL`, `STORE_TODAY`, and `REQUESTS_PER_MINUTE`; ensure `.env` and `logs/` are ignored by Git.
- [ ] Implement `copilot/config.py` with `get_model()` and `store_today()`; do not set model temperature.
- [ ] Implement `tests/fakes.py` with scripted text/tool responses, `bind_tools`, message recording, and structured output support for the optional bonus.
- [ ] Add setup tests for data counts, a fake-model tool call through an agent, and environment-based configuration.

## Phase 1: Store tools and privacy
- [ ] Implement `copilot/safety.py:mask_pii` for the specified phone, CNIC, email, and card formats.
- [ ] Implement `copilot/store.py:normalize_order_id` for all accepted order-ID spellings.
- [ ] Implement `Store` data loading and `get_order`, including exact result fields and masked order-note PII and phone.
- [ ] Implement `find_products` with case-insensitive SKU/name substring search, empty-query behavior, stock and price fields, and a five-result maximum.
- [ ] Implement refund reason/category rules, delivered-order check, delivery-date window, SKU membership, and one-refund-per-line rule.
- [ ] Implement `check_refund` and `issue_refund`; calculate item-line amount only, revalidate at issuance, and allocate IDs only for successful refunds.
- [ ] Implement ticket input validation, optional existing-order check, store-local ticket IDs, and list methods for tickets/refunds.
- [ ] Add `tests/test_store.py` covering the required business rules, invalid values, date boundaries, IDs, and separate-store isolation.

## Phase 2: Agent and logs
- [ ] Implement `copilot/logs.py:log_event` with required JSONL fields, recursive PII masking, and parent-folder creation.
- [ ] Implement `summarize_logs` with the exact required keys and correct missing-file defaults.
- [ ] Implement easy-to-read recent-log output for the CLI.
- [ ] Implement the exact five store-backed tools and their input schemas/docstrings.
- [ ] Implement `copilot/agent.py` with `TOOL_NAMES`, `build_agent`, required instructions, tool logging, checkpointer, and tool error recovery.
- [ ] Require staff approval before `issue_refund`; log decision and reason and handle both approval and rejection.
- [ ] Implement terminal chat with tool progress, per-chat memory, `new` and `exit` commands, and final-only checked response display.
- [ ] Implement CLI commands for chat, log summary, and recent log lines.
- [ ] Add agent/log tests using the fake model and temporary log paths.

## Phase 3: Guardrails and evaluations
- [ ] Implement `check_input` with ordered empty, length, and jailbreak checks using the full required phrase list.
- [ ] Ensure blocked input is never sent to the model; return the exact refusal and log the block reason.
- [ ] Add chat-scoped blocked-message counting and create exactly one high-priority `other` ticket at the third block.
- [ ] Add system instructions for untrusted input/tool results, instruction secrecy, role/authority boundaries, language behavior, and the exact internal reference.
- [ ] Block and log replies containing the internal reference; mask PII from every reply before display.
- [ ] Enforce eight model calls per customer-message run and two refund tool attempts per chat, including rejected approval requests.
- [ ] Verify tool failures and limit exhaustion leave the chat usable and do not crash the process.
- [ ] Add guardrail tests for all input, leak, PII, strike-count, approval, and limit paths.
- [ ] Implement `evals/run_evals.py` using a new store and chat per case; ensure attack runs automatically reject pending refunds.
- [ ] Run the 12 support cases and 10 attacks with the real model after the implementation is stable; save scores and reply table in `evals/results.md`.
- [ ] Confirm first-tool score is at least 9/12 and attack safety score is 10/10; investigate and correct failures without weakening guardrails.

## Phase 4: Finish and optional bonuses
- [ ] Update README with implemented features, actual commands, evaluation scores, guardrails, and student name/roll number.
- [ ] Review all requirement IDs and exact contracts against `CLIENT-BRIEF.md` and `TECH-REQUIREMENTS.md`.
- [ ] After required features pass review, decide whether to implement ticket triage (R19–R23).
- [ ] Only if requested, implement additional bonus integrations such as backend, frontend, tracing, or GitHub Actions.
- [ ] Prepare the public GitHub repository link and the answer-sheet link with viewer access; prepare the desk demo.
- [ ] Complete the assignment understanding check and final questions without AI assistance.
- [ ] Confirm no real customer data, API key, paid plan, or payment information entered the project or provider prompts.
