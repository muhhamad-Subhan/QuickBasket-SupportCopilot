# Tasks: 07 Customer web chat

- Plan: specs/07-web-chat/plan.md

> Tick a task only when its completion check passes. Write automated tests before code.

- [x] 1 (W1–W14): Prepare the manual browser checklist. | Files: specs/07-web-chat/tasks.md | Done when: Every screen behavior has a check.
- [x] 2 (W1): Build the login screen. | Files: web/ | Done when: Valid and failed login views work.
- [x] 2a (W9): Add account sign-up and persistent storage. | Files: copilot/accounts.py, copilot/api.py, web/ | Done when: New account creation, duplicate rejection and login after app restart work.
- [x] 2b (W12, W16): Build authenticated shop catalogue and own order history. | Files: copilot/store.py, copilot/api.py, web/ | Done when: Customers can browse products, place orders, review only their own orders and read clear delivery statuses.
- [x] 2c (W12, W17): Add pre-placement basket editing and visible cancellation feedback. | Files: copilot/store.py, copilot/api.py, web/ | Done when: Basket lines can be removed or adjusted before placement; placed orders are read-only; cancellation results are clear.
- [x] 3 (W2–W4): Build chat and private retrieval metadata handling. | Files: web/ | Done when: Pending and completed replies display correctly, with no source label shown to customers.
- [x] 3a (W10, W11, W14, W15): Stream concise replies, keep tool data hidden, send on Enter and interrupt for handover. | Files: copilot/api.py, copilot/customer_agent.py, web/ | Done when: Text streams progressively, tool output and sources stay hidden, and Talk to a person cancels a pending response first.
- [x] 3b (W13): Ensure refund answers follow deterministic store results. | Files: copilot/customer_agent.py, tests/ | Done when: The QB-1001 F-102 damaged-item example reports its eligible Rs 520 result.
- [x] 4 (W5–W7): Add ticket view and conversation controls. | Files: web/ | Done when: Ticket replies, handover, new chat and logout work.
- [x] 5 (W8): Adjust the layout for narrow screens and confirm the page holds no secrets. | Files: web/ | Done when: Responsive narrow-screen rules and no-secret checks pass.
- [ ] 6 (W1–W17): Perform the feature's manual checks from Part 5 of the assignment, including browser shop, streaming, interruption, order status and refund checks. | Files: specs/07-web-chat/tasks.md | Done when: each observed result matches the brief.
- [x] Last: Review the spec, plan and tasks against the implementation and run the project test suite. | Done when: Phase 1 and new tests pass and the documentation matches the work.

## Browser checklist
- [ ] Log in with the supplied C-101 example.
- [ ] Create an account, note its customer ID, stop and restart the app, then log in with the ID and last four phone digits.
- [ ] Try signing up twice with the same phone number and confirm the second attempt shows an error.
- [ ] Try a wrong customer ID and wrong digits and confirm the same clear failure message appears.
- [ ] Ask a help question and confirm the answer is concise and does not name its source.
- [ ] Ask about products and confirm raw product JSON never appears, even briefly.
- [ ] Select Talk to a person and confirm the ticket number, status and asked_for_human reason appear.
- [ ] Reply from the staff desk and confirm the reply, number, status and summary appear in My tickets.
- [ ] Check typing, Send, New chat and Log out.
- [ ] Send with Enter and confirm Shift+Enter inserts a newline.
- [ ] Press Talk to a person during a long reply and confirm the reply stops before handover starts.
- [ ] Add products, adjust basket quantities, remove an accidental item, and place the order; confirm the removed item is not ordered.
- [ ] Review an order after placement and confirm it is read-only.
- [ ] Check an out-for-delivery order says “On the way” and a delivered order says “Delivered”.
- [ ] Request cancellation and confirm an on-screen success message with the ticket ID; on failure, confirm a readable error appears.
- [ ] Try opening another customer's order and confirm it is not returned.
- [ ] Ask `Can I get a refund for the damaged F-102 in QB-1001?` as C-101 and confirm the reply reports the Rs 520 store result.
- [ ] Force a failed chat request and confirm a readable error appears and Send works again.
- [ ] Confirm a reply without a ticket shows no empty ticket section.
- [ ] Inspect the page and confirm it contains no API key or secret and calls only the backend.
- [ ] Repeat the layout check at phone width.
- [ ] On the phone, confirm the site uses the computer's LAN address and the server was started with `--host 0.0.0.0`; confirm chat replies work over the same Wi-Fi.
- [ ] Capture a screenshot of a streamed source-free answer and ticket for the answer sheet.

Automated checks: 226 tests passed, including product-tool stream filtering, removable pre-placement basket items, read-only placed orders, clear delivery labels, visible cancellation feedback and a readable stream failure event. Task 6's browser interactions, including interruption timing and phone-width inspection, still need a hands-on browser session.
