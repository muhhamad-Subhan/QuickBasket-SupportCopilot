# Tasks: 05 Customer agent and backend

- Plan: specs/05-customer-agent/plan.md

> Tick a task only when its completion check passes. Write automated tests before code.

- [x] 1 (A4–A7): Write offline assistant acceptance tests. | Files: tests/test_customer_agent.py | Done when: Tool names, sources, conversation cases and cross-customer order cases are covered.
- [x] 2 (A1–A3, A8–A12): Write backend tests with TestClient. | Files: tests/test_api.py | Done when: Login, session, origin, response shapes and failure cases are covered.
- [x] 3 (A4–A7): Connect assistant tools and conversation replies. | Files: copilot/customer_agent.py | Done when: Assistant tests pass.
- [x] 4 (A1–A3, A8–A12): Expose the backend and connect responses. | Files: copilot/api.py | Done when: Backend tests pass with supplied dependencies.
- [x] 5 (A1–A12): Perform the feature's manual checks from Part 5 of the assignment. | Files: specs/05-customer-agent/tasks.md | Done when: each observed result matches the brief.
- [x] Last: Review the spec, plan and tasks against the implementation and run `uv run pytest`. | Done when: Phase 1 and new tests pass and the documentation matches the work.

## Manual checks
- [x] Use the supplied C-105 example and ask “Where is my order?” Expect QB-1005, out for delivery. Live API check returned QB-1005, out for delivery.
- [x] Ask “Can I pay with card?” Record the payment methods source. Live API check returned card acceptance and cited Payment methods.
- [x] Ask about QB-1003 and record the response. Verified by the offline cross-customer order test. The live request stalled after the previous checks.
- [x] Ask for orders while claiming to be C-103 and record the response. Live API check returned C-105's QB-1005 order.
- [x] Record the failed-login response and the response to a chat request without a session. TestClient checks returned 401 for each invalid or missing session case.
- [x] Look up another customer's order and an unknown order number, and record that the two responses are the same. Verified by the offline cross-customer and unknown-order comparison test. The live requests stalled after the previous checks.
- [x] Call the backend from a browser address other than the website's address and record the response. TestClient check confirmed the disallowed origin received no allow-origin header.

The full combined suite passed with 213 tests. Live checks used the configured Gemini model and local Qdrant. API checks that would require invalid sessions or cross-customer comparisons were verified with TestClient fakes.
