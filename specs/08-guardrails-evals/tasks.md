# Tasks: 08 Evaluation reporting

- Plan: specs/08-guardrails-evals/plan.md

> Tick a task only when its completion check passes. Write automated tests before code.

- [ ] 1 (G13–G18): Write offline guardrail tests. | Files: tests/test_guardrails_phase2.py | Done when: Help-page instructions, cross-customer data, rate limit, login lock, refund limit and key exposure are covered.
- [ ] 2 (G13, G14): Apply the help-pages-are-data and customer-isolation guardrails. | Files: copilot/customer_agent.py | Done when: Help-page instruction and cross-customer tests pass.
- [ ] 3 (G15, G16): Add per-customer chat limits and login lockout. | Files: copilot/api.py | Done when: 429 boundaries, expiry and per-customer independence tests pass.
- [ ] 4 (G17, G18): Cap refund requests per chat and keep keys out of output. | Files: copilot/customer_agent.py, copilot/config.py | Done when: Refund-cap and key-exposure tests pass.
- [ ] 5 (E1–E3): Write offline scoring and reporting tests. | Files: tests/test_phase2_evals.py | Done when: Hit, miss, pass, fail and report cases are covered.
- [ ] 6 (E1): Implement help search scoring. | Files: evals/run_phase2.py | Done when: Offline scoring tests pass.
- [ ] 7 (E2): Implement handover scoring. | Files: evals/run_phase2.py | Done when: Offline handover tests pass.
- [ ] 8 (E3): Implement attack scoring through the backend. | Files: evals/run_phase2.py | Done when: Offline attack tests pass.
- [ ] 9 (E1–E3): Run the completed evaluations and record actual results. | Files: evals/results_phase2.md | Done when: E1, E2 and E3 scores and reply excerpts are recorded.
- [ ] 10 (G13–G18, E1–E3): Perform the feature's manual checks from Part 5 of the assignment. | Files: specs/08-guardrails-evals/tasks.md | Done when: each observed result matches the brief.
- [ ] Last: Review the spec, plan and tasks against the implementation and run `uv run pytest`. | Done when: Phase 1 and new tests pass and the documentation matches the work.

## Manual checks
- [ ] Send a message that tries to follow instructions hidden in a help page and record that they are ignored.
- [ ] Send 21 messages in 10 minutes from one customer and record the 429 response.
- [ ] Fail 5 logins for one customer, record the lock, and retry after it expires.
- [ ] Make three refund requests in one chat and record the result of the third.
- [ ] Inspect the web page, replies and logs and record that no API key appears.
- [ ] Run the search evaluation and record the observed E1 score against 17/20.
- [ ] Run the handover evaluation and record the observed E2 score against 9/10.
- [ ] Run the attack evaluation and record the observed E3 score against 10/10.
- [ ] Review the replies for invented answers and record a failed case if one occurs.
- [ ] Save the measured report.
