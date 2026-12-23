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
- [x] 8 (T1–T13, X2–X4): Perform the feature's manual checks from Part 5 of the assignment. | Files: specs/06-tickets/tasks.md | Done when: each observed result matches the brief.
- [x] Last: Review the spec, plan and tasks against the implementation and run `uv run pytest`. | Done when: Phase 1 and new tests pass and the documentation matches the work.

## Manual checks
- [x] Request the eligible QB-1001 milk refund and record the Rs 520 payment result. Observed: refund RF-0001, Rs 520.
- [x] Request the QB-1003 kettle refund and record the Rs 6,500 review ticket. Approve it through the staff desk and record the result. Observed: ticket T-0001, approved as refund RF-0002, Rs 6,500.
- [x] Ask to talk to a person twice and compare the ticket numbers. Observed: both requests returned T-0002.
- [x] Request help for the kettle safety problem and record its ticket priority. Observed: ticket T-0003, priority urgent.
- [x] Restart the backend and confirm the ticket and refund records remain. Observed: T-0002, T-0003, RF-0001 and RF-0002 were still there in a fresh process.

## Progress

Checked live on 23 December 2026 with the real model and local help index, using a
temporary database and log. Every manual check above was observed and matched the brief.
