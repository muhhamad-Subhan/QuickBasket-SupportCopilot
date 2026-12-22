# Tasks: 06 Tickets and staff desk

- Plan: specs/06-tickets/plan.md

> Tick a task only when its completion check passes. Write automated tests before code.

- [x] 1 (T1–T13, X2–X4): Write offline ticket, triage and refund tests. | Files: tests/test_tickets.py, tests/test_triage.py | Done when: Status, persistence, triage and amount boundaries are covered.
- [x] 2 (T1–T3, X3): Add persistent ticket and refund storage. | Files: copilot/tickets.py, copilot/store.py | Done when: Restart and status tests pass.
- [x] 3 (T6, X4): Add the required ticket triage contract from Phase 1. | Files: copilot/triage.py | Done when: Structured output and priority tests pass.
- [x] 4 (T4–T7, X4): Add handovers and ticket reuse. | Files: copilot/tickets.py | Done when: Handover and duplicate tests pass.
- [x] 5 (T4, T9): Connect handover detection and the ticket message to the chat endpoint. | Files: copilot/api.py | Done when: A handover creates or reuses a ticket before the agent answers, and the reply ends with its number, status and 24-hour message.
- [x] 6 (T8–T10, T13, X2): Add refund outcomes and customer ticket views. | Files: copilot/tickets.py | Done when: Amount and customer response tests pass.
- [x] 7 (T11–T12): Add staff commands and event records. | Files: copilot/cli.py, copilot/tickets.py | Done when: Staff desk and log tests pass.
- [ ] 8 (T1–T13, X2–X4): Perform the feature's manual checks from Part 5 of the assignment. | Files: specs/06-tickets/tasks.md | Done when: each observed result matches the brief.
- [x] Last: Review the spec, plan and tasks against the implementation and run `uv run pytest`. | Done when: Phase 1 and new tests pass and the documentation matches the work.

## Manual checks
- [ ] Request the eligible QB-1001 milk refund and record the Rs 520 payment result.
- [ ] Request the QB-1003 kettle refund and record the Rs 6,500 review ticket. Approve it through the staff desk and record the result.
- [ ] Ask to talk to a person twice and compare the ticket numbers.
- [ ] Request help for the kettle safety problem and record its ticket priority.
- [ ] Restart the backend and confirm the ticket and refund records remain.

## Progress

A live run on 21 December 2026 logged in as C-105 and answered "Where is my order?" with
QB-1005 out for delivery. The next help question returned not-found, and the following
model call did not return, so the run was stopped. Task 8 stays open until the checks are
observed with the live model. The same behaviors are already covered offline by
`tests/test_tickets.py`, `tests/test_triage.py`, `tests/test_api.py` and
`tests/test_customer_agent.py`.
