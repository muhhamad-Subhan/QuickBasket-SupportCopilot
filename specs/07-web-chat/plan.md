# Plan: 07 Customer web chat

- Spec: specs/07-web-chat/spec.md

> The plan describes how to meet the spec.

## 1. Approach
Provide a phone-friendly web chat where customers can ask questions and follow tickets. The page holds no secrets and talks only to the backend, which owns the keys and the session. Follow the Phase 2 technical contracts and keep the Phase 1 staff copilot working. Use supplied fictional data and offline fakes for automated checks.

## 2. Files
| File | New or changed | What it does |
|---|---|---|
| `web/` | `New` | `HTML, CSS and JavaScript for customer chat and tickets.` |
| `copilot/api.py` | `Changed` | `Serve the page and connect existing responses.` |
| `copilot/customer_agent.py` | `Changed` | `Keep answers concise and apply store refund results to explicit order-item requests.` |
| `copilot/store.py` | `Changed` | `Persist new shop orders and validate basket items and totals.` |
| `specs/07-web-chat/tasks.md` | `New` | `Track manual checks at desktop and phone widths.` |

## 3. Data
Keep current conversation, temporary basket and displayed ticket list in page state. Persist shop orders in the configured SQLite database with customer ownership. Keep retrieved source metadata internal. Refund actions use the store's existing eligibility rules and refund records.

## 4. Functions
| Function | Input | Output | Rules |
|---|---|---|---|
| `GET /` | `None` | `Web chat page` | `W1–W8, W10–W12, W14–W17` |
| `POST /api/login` | `Customer ID and last4` | `Login response` | `W1` |
| `POST /api/signup` | `Name, phone number and area` | `Assigned customer ID and name` | `W9` |
| `POST /api/chat/stream` | `Chat ID and message` | `Streamed reply and final ticket metadata` | `W2–W4, W10, W14–W15` |
| `GET /api/tickets` | `Current session` | `Ticket list` | `W5` |
| `POST /api/logout` | `Current session` | `ok` | `W7` |
| `GET /api/shop/products` | `Current session` | `Product catalogue` | `W12` |
| `GET /api/shop/orders` | `Current session` | `Own order list with readable delivery status` | `W12, W16` |
| `POST /api/shop/orders` | `Product quantities` | `New order` | `W12` |
| `POST /api/shop/orders/{order_id}/cancel` | `Own order ID` | `Staff cancellation request ticket` | `W12, W17` |

## 4a. Server stream
Use server-sent events with `delta`, `done` and `error` events. A disconnected response cancels the asynchronous agent run. A handover starts in a fresh chat thread after the browser aborts the interrupted reply.

## 5. Screens
Use sign-up and login views, chat view, My tickets view and Shop. Store new fictional customer accounts and customer orders in SQLite. Show concise streamed chat text; source metadata remains internal. Enter sends a message, Shift+Enter adds a newline, and Talk to a person cancels the active stream before requesting handover. Show product browsing, editable basket quantities with removal before placement, read-only order history with clear delivery statuses, and visible cancellation request feedback. Real payment processing and staff-side cancellation are out of scope.

## 6. Test plan
| Test name | Checks criterion | Test file |
|---|---|---|
| `test_W1_login_page_and_failure_message_are_present` | W1-a | `tests/test_web_chat.py` |
| `test_W2_to_W7_chat_controls_and_backend_endpoints_are_present` | W2, W4–W7 | `tests/test_web_chat.py` |
| `test_W3_W4_W5_reply_hides_sources_and_keeps_public_ticket_fields` | W3, W4, W5 | `tests/test_web_chat.py` |
| `test_W8_page_calls_backend_and_has_phone_layout_without_secrets` | W8 | `tests/test_web_chat.py` |
| `test_signup_creates_persistent_account_that_can_log_in` | W9-a, W9-b | `tests/test_web_chat.py` |
| `test_signup_rejects_duplicate_phone_and_invalid_fields` | W9-c | `tests/test_web_chat.py` |
| `test_shop_places_and_lists_only_customer_orders_while_basket_is_editable` | W12-a–W12-c, W12-e, W16-a | `tests/test_web_chat.py` |
| `test_shop_cancellation_creates_staff_request_without_changing_order_status` | W12-d, W17-a | `tests/test_web_chat.py` |
| `test_streamed_explicit_refund_uses_the_store_result` | W13-a | `tests/test_web_chat.py` |
| `test_stream_delivers_reply_and_enter_or_talk_controls_are_wired` | W10-a, W10-b, W14 implementation wiring | `tests/test_web_chat.py` |
| W14 interruption timing | W14-a | Browser checklist in tasks.md |
| `test_stream_never_exposes_product_tool_json` | W15-a | `tests/test_web_chat.py` |
| Cancellation success and failure feedback | W17-a | `tests/test_web_chat.py` and browser checklist |

## 7. Risks
- Check the acceptance criteria against the supplied brief before implementation.
- Use temporary storage and fakes for automated tests; keep Phase 1 tests passing.
- Never put a key or token in the page or in browser storage that the page does not need.
- A failed request must restore the Send button instead of leaving the chat stuck.
- Record manual evidence only after running the relevant checks.
- Disconnecting a browser stream must cancel the in-progress model operation before handover starts.
- Order ownership must be enforced by the backend; basket edits must be completed before order submission.
- The browser must not display the source names returned as internal retrieval metadata.
- Keep new shop orders in the configured database and enforce owner checks on each read and mutation.
- Cancellation follows the supplied policy: create a staff request and leave the order status unchanged until staff acts.
