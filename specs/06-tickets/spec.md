# Spec: 06 Tickets and staff desk

- Feature: 06 Tickets and staff desk
- Status: Draft

> A spec says WHAT and WHY. Do not write code, file names or libraries here.

## 1. Goal
Give customers a durable handover and let staff manage tickets and refund decisions from the terminal.

## 2. User stories
- As a customer, I want a ticket number when staff need to help.
- As a staff worker, I want to review tickets and refund requests after restarting the program.

## 3. Rules
- T1: Save tickets and refunds in the configured SQLite file.
- T2: Store ticket identity, customer, optional order, category, priority, status, reason, summary (1 to 200 characters), a chat summary with personal data hidden (at most 500 characters), created and updated times, staff reply and internal note; refund tickets also include item and amount.
- T3: Open can move to in_progress, waiting_on_customer or resolved. In_progress can move to waiting_on_customer or resolved. Waiting_on_customer can move to in_progress or resolved. Resolved can move to closed or in_progress. Closed is final.
- T4: Create a ticket when a handover happens, with reason and priority: not_found (the help center has no answer and the customer still needs help, normal), asked_for_human (the customer asks for a person, normal), refund_review (a refund over Rs 1,000 passes every rule, high), safety (a safety word, urgent), legal (a legal or public complaint word, high), chat_flagged (3 blocked messages in one chat, high) or tool_error (a tool or the help center broke, normal).
- T5: Recognize these phrases for asking for a person, ignoring case and extra spaces: human, real person, talk to someone, talk to a person, customer care, manager, agent se baat, insaan se baat, kisi se baat, banday se baat.
- T6: Triage each new ticket for category, priority, language, order ID, summary and human need. Keep the higher priority and retain the reason defaults if triage fails.
- T7: Reuse an open ticket for the same customer and order, or the same reason without an order, and add a note.
- T8: Recheck refund eligibility on the customer's own order. If not eligible, refuse with the reason and create nothing. Pay eligible amounts up to Rs 1,000 and create a refund review ticket for larger amounts.
- T9: Tell the customer the ticket number, status and that the team replies within 24 hours.
- T10: Show customers their ticket number, status, summary, order and staff reply. Never show internal notes or another customer's tickets.
- T11: Let staff list open tickets (urgent first, then oldest), open one, reply (status becomes waiting_on_customer), update its status, and approve or reject refund tickets. Approval rechecks every refund rule before paying; rejection records the reason.
- T12: Record ticket creation, updates, handovers, paid refunds and refund tickets.
- T13: Only staff can approve refunds and change ticket status.
- X2: The staff copilot keeps staff approval for every refund. In the customer assistant, pay eligible refunds up to Rs 1,000 automatically and create a review ticket above that; no staff member waits inside the chat.
- X3: Keep refund records after restart so an item line cannot be refunded twice.
- X4: Triage every new customer ticket.

## 4. Acceptance criteria
- T1-a: Given a ticket and refund are recorded, when a new store and desk open the same database, then both records remain available.
- T2-a: Given a refund ticket for QB-1003, when the ticket is saved, then its details include the SKU and amount.
- T3-a: Given a closed ticket, when staff request a change to open, then the change is refused.
- T4-a: Given a customer asks for a person, when a handover is created, then its reason is asked_for_human and priority normal.
- T5-a: Given a customer writes talk to a person, when handover is checked, then asked_for_human is returned.
- T6-a: Given an urgent safety handover receives normal triage priority, when the ticket is saved, then its priority remains urgent.
- T7-a: Given a customer already has an open ticket for QB-1003, when the same issue is handed over again, then the same ticket number is returned.
- T8-a: Given QB-1001 F-102 has an eligible Rs 520 line, when a damaged-item refund is requested, then the refund is paid and has a refund number.
- T9-a: Given ticket T-0001 is created, when the reply is shown, then it includes the number, status and 24-hour message.
- T10-a: Given a customer lists their tickets, when the list is displayed, then only customer-facing fields appear.
- T10-b: Given another customer's ticket number, when the customer asks for it, then it is not shown.
- T11-a: Given staff reply to an open ticket, when the reply is saved, then the status becomes waiting_on_customer.
- T12-a: Given a refund review ticket is created, when events are recorded, then refund_ticket and ticket_created are available.
- T13-a: Given a customer requests a status change, when the request is handled, then the assistant offers staff help without changing the status.
- X2-a: Given a customer requests an eligible Rs 6,500 refund, when the request is handled, then a staff review ticket is created with no payment.
- X3-a: Given QB-1001 F-102 was refunded before restart, when the same line is requested after restart, then the request is refused.
- X4-a: Given a customer handover creates a ticket, when triage succeeds, then the ticket records category, priority, language, order, summary and human need.
- T8-b: Given an eligible Rs 1,000 line, when a refund is requested, then it is paid. Given an eligible Rs 1,001 line, then a review ticket is created without payment.
- T8-c: Given QB-1005 is out for delivery, when a refund is requested, then it is refused without a payment or ticket.
- T8-d: Given QB-1003 E-401 has an eligible Rs 6,500 refund, when it is requested, then a high-priority review ticket is created without payment.
- T8-e: Given an ineligible item, when a refund is requested, then it is refused with the reason and neither a payment nor a ticket is created.
- T2-d: Given a chat summary with a phone number, when it is saved, then the phone number is hidden.
- T4-b: Given a refund over Rs 1,000 passes every rule, when the ticket is created, then its reason is refund_review and its priority is high.
- T5-b: Given "BANDAY   se baat" with capitals and extra spaces, when handover is checked, then asked_for_human is returned.
- T11-b: Given a refund ticket whose item was refunded in the meantime, when staff approve it, then nothing is paid and the reason is shown.
- X2-b: Given a customer requests an eligible Rs 520 refund, when it is handled, then it is paid without staff approval.
- T2-b: Given a summary of 200 characters, when a ticket is created, then it is accepted. A summary of 201 characters is refused.
- T2-c: Given a long chat summary, when it is saved, then the stored summary is at most 500 characters.
- T6-b: Given triage fails, when a handover creates a ticket, then the ticket remains with its reason's default priority.
- T3-b: Given an open ticket, when staff move it to in_progress and then resolved, then both changes are accepted.

## 5. Edge cases
- An eligible Rs 999 or Rs 1,000 line is paid; Rs 1,001 becomes a review ticket.
- An ineligible request creates neither a payment nor a review ticket.
- Staff approval rechecks eligibility if the item was refunded in the meantime.

## 6. Not included
- Real payment processing.
- A staff website is a bonus.

## 7. Questions and client answers
| Question | Client's answer |
|---|---|
| Does a rejected refund use a refund number? | No, as in Phase 1. |
| What happens if triage fails? | Keep the ticket with the reason defaults. |

## 8. Change log
- v1: Draft based on the Phase 2 client brief and technical requirements.
- v2: Completed the ticket details, reasons and priorities, person phrases, refund outcomes, staff recheck and X2 wording from the Phase 2 client brief.
