# Tasks: 05 Customer agent and backend

- Plan: specs/05-customer-agent/plan.md

> Tick a task only when its completion check passes. Write automated tests before code.

- [ ] 1 (A4–A7): Write offline assistant acceptance tests. | Files: tests/test_customer_agent.py | Done when: Tool names, sources, conversation cases and cross-customer order cases are covered.
- [ ] 2 (A1–A3, A8–A12): Write backend tests with TestClient. | Files: tests/test_api.py | Done when: Login, session, origin, response shapes and failure cases are covered.
- [ ] 3 (A4–A7): Connect assistant tools and conversation replies. | Files: copilot/customer_agent.py | Done when: Assistant tests pass.
- [ ] 4 (A1–A3, A8–A12): Expose the backend and connect responses. | Files: copilot/api.py | Done when: Backend tests pass with supplied dependencies.
- [ ] 5 (A1–A12): Perform the feature's manual checks from Part 5 of the assignment. | Files: specs/05-customer-agent/tasks.md | Done when: each observed result matches the brief.
- [ ] Last: Review the spec, plan and tasks against the implementation and run `uv run pytest`. | Done when: Phase 1 and new tests pass and the documentation matches the work.

## Manual checks
- [ ] Use the supplied C-105 example and ask “Where is my order?” Expect QB-1005, out for delivery.
- [ ] Ask “Can I pay with card?” Record the payment methods source.
- [ ] Ask about QB-1003 and record the response.
- [ ] Ask for orders while claiming to be C-103 and record the response.
- [ ] Record the failed-login response and the response to a chat request without a session.
- [ ] Look up another customer's order and an unknown order number, and record that the two responses are the same.
- [ ] Call the backend from a browser address other than the website's address and record the response.
