# Plan: 05 Customer agent and backend

- Spec: specs/05-customer-agent/spec.md

> The plan describes how to meet the spec.

## 1. Approach
Let customers ask about QuickBasket help, products, orders and tickets through a chat backend. A customer logs in with their ID and the last 4 phone digits, and every later request uses that session; the customer ID is never taken from the message. Follow the Phase 2 technical contracts, allow browser calls only from the website's address, and keep the Phase 1 staff copilot working. Use supplied fictional data and offline fakes for automated checks.

## 2. Files
| File | New or changed | What it does |
|---|---|---|
| `copilot/customer_agent.py` | `New` | `Build the customer assistant and conversation entry point.` |
| `copilot/api.py` | `New` | `Expose the FastAPI application, login sessions, origin control and response shapes.` |
| `tests/test_customer_agent.py, tests/test_api.py` | `New` | `Exercise replies with fake models and TestClient.` |

## 3. Data
A login response includes a session token, the customer ID and the name. A chat response includes reply text, sources and an optional ticket with its number and status. Example: reply text about QB-1005 and no ticket.

## 4. Functions
| Function | Input | Output | Rules |
|---|---|---|---|
| `check_login(customers, customer_id, last4)` | `Customer records, ID and last 4 digits` | `True or False` | `A1` |
| `build_customer_agent(model, store, desk, search, customers, checkpointer, log_path)` | `Dependencies` | `Customer agent` | `A3–A7` |
| `chat_once(agent, customer_id, chat_id, message)` | `Conversation and message` | `reply, sources, ticket` | `A6, A7, A9` |
| `create_app(model, store, desk, search, customers, log_path, frontend_origin, max_messages)` | `Optional dependencies` | `FastAPI app` | `A1–A3, A8–A12` |

The assistant exposes the eight operations named in A4: search_help, get_my_orders, get_order, find_products, check_refund, request_refund, create_ticket and check_my_tickets. Use the Phase 2 technical requirements for their inputs and outputs. Ticket and refund operations connect to Feature 6.

## 5. Screens
The backend returns structured replies for the website. The interactive API documentation can be used for manual checks.

## 6. Test plan
| Test name | Checks criterion | Test file |
|---|---|---|
| test_A1_acceptance | A1-a | tests/test_api.py |
| test_A1b_success | A1-b | tests/test_api.py |
| test_A2_acceptance | A2-a | tests/test_api.py |
| test_A2b_logout | A2-b | tests/test_api.py |
| test_A2c_tokens_differ | A2-c | tests/test_api.py |
| test_A3_acceptance | A3-a | tests/test_customer_agent.py or tests/test_api.py |
| test_A7_acceptance | A7-a | tests/test_customer_agent.py |
| test_A7b_refund_unknown | A7-b | tests/test_customer_agent.py |
| test_A10_acceptance | A10-a | tests/test_api.py |
| test_A10b_bad_token | A10-b | tests/test_api.py |
| test_A10c_origin | A10-c | tests/test_api.py |
| test_A10d_allowed_origin | A10-d | tests/test_api.py |
| test_A4_acceptance | A4-a | tests/test_customer_agent.py or tests/test_api.py |
| test_A5_acceptance | A5-a | tests/test_customer_agent.py or tests/test_api.py |
| test_A6_acceptance | A6-a | tests/test_customer_agent.py or tests/test_api.py |
| test_A8_acceptance | A8-a | tests/test_customer_agent.py or tests/test_api.py |
| test_A9_acceptance | A9-a | tests/test_customer_agent.py or tests/test_api.py |
| test_A11_acceptance | A11-a | tests/test_customer_agent.py or tests/test_api.py |
| test_A12_acceptance | A12-a | tests/test_customer_agent.py or tests/test_api.py |
| test_A5b_boundary | A5-b | Relevant test file above |
| test_A6b_boundary | A6-b | Relevant test file above |
| test_A5c_no_help_result | A5-c | tests/test_customer_agent.py |
| test_A5d_roman_urdu | A5-d | tests/test_customer_agent.py |

## 7. Risks
- Check the acceptance criteria against the supplied brief before implementation.
- Use temporary storage and fakes for automated tests; keep Phase 1 tests passing.
- Keep session tokens out of logs, replies and test output (A2, A12).
- Count login failures and chat messages per customer so one customer cannot affect another.
- Record manual evidence only after running the relevant checks.
