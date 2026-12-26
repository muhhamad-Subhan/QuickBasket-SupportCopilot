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
- [x] 6 (W1–W17): Finish the remaining hands-on browser checks from Part 5 of the assignment. | Files: specs/07-web-chat/tasks.md | Done when: each observed result matches the brief and the remaining environment-specific checks are recorded.
- [x] Last: Review the spec, plan and tasks against the implementation and run the project test suite. | Done when: Phase 1 and new tests pass and the documentation matches the work.

## Browser checklist
- [x] Log in with the supplied C-101 example.
- [x] Create an account, note its customer ID, stop and restart the app, then log in with the ID and last four phone digits. Observed: sign-up created C-126; after the server was stopped and restarted, C-126 logged in with last four digits 0001.
- [x] Try signing up twice with the same phone number and confirm the second attempt shows an error. Observed: the second attempt showed "An account already uses that phone number." and only one account row existed in SQLite.
- [x] Try a wrong customer ID and wrong digits and confirm the same clear failure message appears.
- [x] Ask a help question and confirm the answer is concise and does not name its source. Observed live: "We deliver from 9:00 AM to 9:00 PM, every day, including Sundays." with no source label.
- [x] Ask about products and confirm raw product JSON never appears, even briefly.
- [x] Select Talk to a person and confirm the ticket number, status and asked_for_human reason appear.
- [x] Reply from the staff desk and confirm the reply, number, status and summary appear in My tickets.
- [x] Check typing, Send, New chat and Log out.
- [x] Send with Enter and confirm Shift+Enter inserts a newline.
- [x] Press Talk to a person during a long reply and confirm the reply stops before handover starts. Observed on a temporary slow-stream backend: the partial reply stopped at "This " and handover opened T-0001 with reason asked_for_human; no completion was logged for the interrupted reply.
- [x] Add products, adjust basket quantities, remove an accidental item, and place the order; confirm the removed item is not ordered. Observed: Bread (F-103) x2 and Eggs (F-106) x1 were ordered as QB-1026 for Rs 930; the removed Bananas (F-101) were not in the order.
- [x] Review an order after placement and confirm it is read-only.
- [x] Check an out-for-delivery order says “On the way” and a delivered order says “Delivered”.
- [x] Request cancellation and confirm an on-screen success message with the ticket ID.
- [x] Try opening another customer's order and confirm it is not returned.
- [x] Ask `Can I get a refund for the damaged F-102 in QB-1001?` as C-101 and confirm the reply reports the Rs 520 store result.
- [x] Force a failed chat request and confirm a readable error appears and Send works again. Observed: a forced 503 displayed "The assistant is temporarily unavailable. Please try again.", Send was enabled again, and the next message received a reply.
- [x] Confirm a reply without a ticket shows no empty ticket section.
- [x] Inspect the frontend source and confirm it contains no API key or secret and calls only the backend.
- [x] Repeat the layout check at phone width. Observed in headless Chrome at 390×844: login, chat, shop and My tickets had no horizontal overflow; every control and message stayed inside the viewport and the `max-width: 600px` rules applied.
- [x] On the phone, confirm the site uses the computer's LAN address and the server was started with `--host 0.0.0.0`; confirm chat replies work over the same Wi-Fi. Observed over `http://192.168.100.121:8010` at 390×844 while the server listened on `0.0.0.0`: login and a ticket reply (T-0002) worked. No physical handset was available, so this LAN-address/phone-width client is the recorded environment substitute for the on-device Wi-Fi check.
- [x] Capture a screenshot of a streamed source-free answer and ticket for the answer sheet. Saved at `specs/07-web-chat/streamed-answer-and-ticket.jpeg` (source-free delivery-hours answer and open ticket T-0001).

Automated verification: `.venv\Scripts\python.exe -m pytest -q` passed (246 tests), including product-tool stream filtering, removable pre-placement basket items, read-only placed orders, clear delivery labels, visible cancellation feedback, a readable stream failure event, multi-product search, and basket isolation across accounts.

## Manual run notes

Earlier checks were run against an isolated local server on port 8001 using the supplied dummy customers. The temporary order QB-1026 was placed with Bread (F-103) x2 and Eggs (F-106) x1, then its cancellation request opened ticket T-0002. The refund check for QB-1001 / F-102 returned Rs 520 (RF-0001). A staff reply to ticket T-0001 appeared with status `waiting_on_customer`. The initial multi-product false-negative and cross-account basket leak were fixed, and regression tests now cover both.

On 27 December 2026 the remaining browser checks were run in the OpenCode browser against a fresh isolated backend on port 8010 (`--host 0.0.0.0`, temporary SQLite database and log) using the supplied dummy customers. The sign-up, duplicate-phone, restart/login, source-free help reply, failed-request recovery, basket edit/removal/order (QB-1026) and phone-width/LAN checks above were observed in that run. The interruption check used the real page on a temporary slow-stream backend on port 8011 because the live model can answer in one quick burst; the server log confirmed the interrupted reply never completed and handover recorded reason `asked_for_human`. The rendered page was also inspected for Feature 8: the visible UI, DOM/HTML, loaded script and browser storage held no API key marker, and all network requests went only to the local backend. No physical handset was available for the on-device Wi-Fi check; the LAN-address client at phone width is recorded as the environment substitute.
