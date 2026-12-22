# Plan: 06 Tickets and staff desk

- Spec: specs/06-tickets/spec.md

> The plan describes how to meet the spec.

## 1. Approach
Give customers a durable handover and let staff manage tickets and refund decisions from the terminal. Follow the Phase 2 technical contracts and keep the Phase 1 staff copilot working. Use supplied fictional data and offline fakes for automated checks.

## 2. Files
| File | New or changed | What it does |
|---|---|---|
| `copilot/tickets.py` | `New` | `Ticket desk, handover, status changes and staff decisions.` |
| `copilot/triage.py` | `New` | Add the Phase 1 structured ticket triage contract required by X4. |
| `copilot/store.py` | `Changed` | `Persist refunds and Phase 1 tickets when db_path is provided.` |
| `copilot/api.py` | `Changed` | `Detect a handover before the agent runs and append the ticket message.` |
| `copilot/cli.py` | `Changed` | `Expose staff desk commands.` |
| `tests/test_tickets.py` | `New` | `Check ticket lifecycle and refund boundaries using temporary databases.` |
| `tests/test_triage.py` | `New` | `Check triage output, priority rules and failure defaults.` |

## 3. Data
A ticket includes its ID, customer, reason, status, priority, summary, timestamps and staff notes. A refund review also stores its SKU and amount. Example: T-0001, refund_review, open, Rs 6,500.

## 4. Functions
| Function | Input | Output | Rules |
|---|---|---|---|
| `Store(data_dir, today, db_path)` | `Store data and database path` | `Persistent store` | `X3` |
| `REASONS, STATUSES, MOVES` | `None` | `Reason priorities, statuses and allowed changes` | `T3, T4` |
| `detect_handover(text)` | `Customer message` | `safety, legal, asked_for_human or None` | `T4, T5` |
| `TicketDesk(db_path)` | `SQLite path or :memory:` | `Ticket desk` | `T1–T3` |
| `desk.create(customer_id, reason, summary, category, priority, order_id, chat_summary, refund)` | `Ticket details` | `ok, ticket_id, status, existing or error` | `T2, T4–T7` |
| `desk.for_customer(customer_id), desk.open_tickets()` | `Customer ID or none` | `Ticket lists` | `T10–T11` |
| `desk.set_status, desk.reply, desk.add_note` | `Ticket ID and change` | `Updated result` | `T3, T11` |
| `approve_refund_ticket, reject_refund_ticket` | `Desk, ticket ID and reason if rejected` | `Decision result` | `T8, T11` |
| `triage_message(text, model)` | `Customer message and model` | `TicketTriage` | `T6, X4` |
| `apply_priority_rules(triage, text)` | `Triage and message` | `Updated TicketTriage` | `T6, X4` |

## 5. Screens
Staff use terminal commands to list, inspect, reply to and update tickets, and to decide refund reviews. Customers see ticket number and status in chat.

## 6. Test plan
| Test name | Checks criterion | Test file |
|---|---|---|
| test_T1_acceptance | T1-a | tests/test_tickets.py |
| test_T2_acceptance | T2-a | tests/test_tickets.py |
| test_T3_acceptance | T3-a | tests/test_tickets.py |
| test_T4_acceptance | T4-a | tests/test_tickets.py |
| test_T5_acceptance | T5-a | tests/test_tickets.py |
| test_T6_acceptance | T6-a | tests/test_tickets.py |
| test_T7_acceptance | T7-a | tests/test_tickets.py |
| test_T8_acceptance | T8-a | tests/test_tickets.py |
| test_T9_acceptance | T9-a | tests/test_tickets.py |
| test_T10_acceptance | T10-a | tests/test_tickets.py |
| test_T10b_other_customer_ticket | T10-b | tests/test_tickets.py |
| test_T11_acceptance | T11-a | tests/test_tickets.py |
| test_T12_acceptance | T12-a | tests/test_tickets.py |
| test_T13_acceptance | T13-a | tests/test_tickets.py |
| test_X2_acceptance | X2-a | tests/test_tickets.py |
| test_X3_acceptance | X3-a | tests/test_tickets.py |
| test_X4_acceptance | X4-a | tests/test_tickets.py |
| test_T8b_boundary | T8-b | Relevant test file above |
| test_T8c_boundary | T8-c | Relevant test file above |
| test_T3b_boundary | T3-b | Relevant test file above |
| test_T2b_summary_limit | T2-b | tests/test_tickets.py |
| test_T2c_summary_boundary | T2-c | tests/test_tickets.py |
| test_T6b_triage_failure | T6-b | tests/test_tickets.py |
| test_T8d_large_refund | T8-d | tests/test_tickets.py |
| test_T8e_ineligible | T8-e | tests/test_tickets.py |
| test_T2d_chat_summary_pii | T2-d | tests/test_tickets.py |
| test_T4b_refund_priority | T4-b | tests/test_tickets.py |
| test_T5b_roman_urdu_phrase | T5-b | tests/test_tickets.py |
| test_T11b_approval_recheck | T11-b | tests/test_tickets.py |
| test_X2b_small_refund_paid | X2-b | tests/test_tickets.py |

## 7. Risks
- Check the acceptance criteria against the supplied brief before implementation.
- Use temporary storage and fakes for automated tests; keep Phase 1 tests passing.
- Hide personal data in the chat summary before it is stored, not only in the chat reply.
- Recheck every refund rule at staff approval; a ticket may be old by the time staff open it.
- Record manual evidence only after running the relevant checks.
