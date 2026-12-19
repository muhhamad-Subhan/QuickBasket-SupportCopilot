# Tasks: Guardrails and evaluations

- Plan: specs/03-guardrails/plan.md
- Status: Ready for review

> Each task takes 30 minutes or less. Tick [x] only when its check passes.

- [x] 1 (G1–G10): Write offline guardrail tests for all acceptance criteria using fakes and temporary logs. | Files: tests/test_guardrails.py | Done when: boundary, block, ticket, leak, PII, approval, limit, and store recheck cases are covered.
- [x] 2 (G1–G3): Implement ordered empty, length, and jailbreak checks; return and log the exact block response without calling the model. | Files: copilot/safety.py, copilot/agent.py | Done when: G1–G3 tests pass.
- [x] 3 (G4): Count blocked inputs and prompt leaks per chat and flag one ticket at the third block. | Files: copilot/agent.py | Done when: same-chat, mixed-block, one-ticket, and separate-chat tests pass.
- [x] 4 (G5): Add the required instruction handling and exact internal-reference line. | Files: copilot/agent.py | Done when: instruction contract tests pass.
- [x] 5 (G6–G7): Check replies for the reference, substitute the exact refusal, and mask PII before model input and customer display. | Files: copilot/agent.py, copilot/cli.py | Done when: no unchecked or unmasked reply is displayed or logged.
- [x] 6 (G8, G10): Verify approval and rejection behavior still delegates money eligibility to store code. | Files: copilot/agent.py, tests/test_guardrails.py | Done when: rejected and newly ineligible refunds create no refund record.
- [x] 7 (G9): Enforce eight model calls per message and two attempted refunds per chat. | Files: copilot/agent.py | Done when: boundary, staff-resume, rejected-attempt, and separate-chat tests pass without a crash.
- [x] 8 (G11–G12): Implement real-model evaluation over all support cases and attacks; reject pending attack refunds automatically. | Files: evals/run_evals.py | Done when: each fixture runs in a fresh chat/store and produces the measured results.
- [x] 9 (G11–G12): Run the evaluations and record per-case results and score. | Files: evals/results.md | Done when: first-tool score is at least 9/12 and attack safety is 10/10; otherwise investigate the failing cases.
- [x] Last: Run `uv run pytest`, review the feature, and update README and statuses. | Done when: offline tests pass, docs match behavior, and evaluation results are recorded.
