# Tasks: 07 Customer web chat

- Plan: specs/07-web-chat/plan.md

> Tick a task only when its completion check passes. Write automated tests before code.

- [x] 1 (W1–W14): Prepare the manual browser checklist. | Files: specs/07-web-chat/tasks.md | Done when: Every screen behavior has a check.
- [x] 2 (W1): Build the login screen. | Files: web/ | Done when: Valid and failed login views work.
- [x] 2a (W9): Add account sign-up and persistent storage. | Files: copilot/accounts.py, copilot/api.py, web/ | Done when: New account creation, duplicate rejection and login after app restart work.
- [x] 2b (W12): Build authenticated shop catalogue and own order history. | Files: copilot/store.py, copilot/api.py, web/ | Done when: Customers can browse products, place orders and review only their own orders.
- [x] 2c (W12): Add placed-order edit and staff cancellation request. | Files: copilot/store.py, copilot/api.py, web/ | Done when: Placed orders can be edited; later statuses reject edits; cancellation creates a staff ticket without falsely changing status.
- [x] 3 (W2–W4): Build chat and private retrieval metadata handling. | Files: web/ | Done when: Pending and completed replies display correctly, with no source label shown to customers.
- [x] 3a (W10, W11, W14): Stream concise replies, send on Enter, hide sources and interrupt for handover. | Files: copilot/api.py, copilot/customer_agent.py, web/ | Done when: Text streams progressively, sources stay hidden, and Talk to a person cancels a pending response first.
- [x] 3b (W13): Ensure refund answers follow deterministic store results. | Files: copilot/customer_agent.py, tests/ | Done when: The QB-1001 F-102 damaged-item example reports its eligible Rs 520 result.
- [x] 4 (W5–W7): Add ticket view and conversation controls. | Files: web/ | Done when: Ticket replies, handover, new chat and logout work.
- [x] 5 (W8): Adjust the layout for narrow screens and confirm the page holds no secrets. | Files: web/ | Done when: Responsive narrow-screen rules and no-secret checks pass.
- [ ] 6 (W1–W14): Perform the feature's manual checks from Part 5 of the assignment, including browser shop, streaming, interruption and refund checks. | Files: specs/07-web-chat/tasks.md | Done when: each observed result matches the brief.
- [x] Last: Review the spec, plan and tasks against the implementation and run the project test suite. | Done when: Phase 1 and new tests pass and the documentation matches the work.

## Browser checklist
- [ ] Log in with the supplied C-101 example.
- [ ] Create an account, note its customer ID, stop and restart the app, then log in with the ID and last four phone digits.
- [ ] Try signing up twice with the same phone number and confirm the second attempt shows an error.
- [ ] Try a wrong customer ID and wrong digits and confirm the same clear failure message appears.
- [ ] Ask a help question and confirm the answer is concise and does not name its source.
- [ ] Select Talk to a person and confirm the ticket number, status and asked_for_human reason appear.
- [ ] Reply from the staff desk and confirm the reply, number, status and summary appear in My tickets.
- [ ] Check typing, Send, New chat and Log out.
- [ ] Send with Enter and confirm Shift+Enter inserts a newline.
- [ ] Press Talk to a person during a long reply and confirm the reply stops before handover starts.
- [ ] Place an order, review it, edit it while placed, and request cancellation; confirm only a ticket is made and order status is unchanged.
- [ ] Try opening another customer's order and confirm it is not returned.
- [ ] Ask `Can I get a refund for the damaged F-102 in QB-1001?` as C-101 and confirm the reply reports the Rs 520 store result.
- [ ] Force a failed chat request and confirm a readable error appears and Send works again.
- [ ] Confirm a reply without a ticket shows no empty ticket section.
- [ ] Inspect the page and confirm it contains no API key or secret and calls only the backend.
- [ ] Repeat the layout check at phone width.
- [ ] Capture a screenshot of a streamed source-free answer and ticket for the answer sheet.

Automated checks: 224 tests passed, including the normal streaming response, shop ownership/edit/cancellation, responsive CSS and exact refund-result checks. Task 6's browser interactions, including interruption timing and phone-width inspection, remain unchecked because no browser session is available in this chat.
