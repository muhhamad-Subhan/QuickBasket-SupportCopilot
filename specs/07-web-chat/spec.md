# Spec: 07 Customer web chat

- Feature: 07 Customer web chat
- Status: Draft

> A spec says WHAT and WHY. Do not write code, file names or libraries here.

## 1. Goal
Provide a phone-friendly web chat where customers can ask questions and follow tickets.

## 2. User stories
- As a customer, I want concise grounded answers without internal source labels.
- As a customer, I want to see staff replies in My tickets.

## 3. Rules
- W1: Show a login screen with customer ID and last four phone digits, including a clear failure message.
- W2: Show the chat history, message box and Send button; disable Send and show typing while waiting.
- W3: Use retrieved help sources to ground answers, but keep source labels internal and never show them to customers.
- W4: Display the ticket number and status when a ticket is created.
- W5: Provide a My tickets view with ticket number, status, summary and staff reply, never internal notes or other customers' tickets.
- W6: Provide a Talk to a person button that hands the chat to our team with reason asked_for_human.
- W7: New chat starts a fresh conversation and Log out ends the session.
- W8: Make the page usable at phone width, keep every API key and secret out of it, and let it talk only to our backend.
- W9: Let a new customer create an account with their name, phone number and area; save it so they can log in later with their customer ID and the last four phone digits.
- W10: Stream assistant replies as they arrive, keep replies concise, and let the customer press Enter to send.
- W11: Keep help source names out of customer-visible answers and the website.
- W12: Let customers browse products, edit their basket before placing an order, review their own orders and request cancellation of eligible orders. Orders cannot be edited after placement; cancellation requests go to staff as required by store policy.
- W13: For refund questions and requests, use the store refund checker and its result. Do not reject an eligible item based on a generic statement that only delivered orders qualify.
- W14: Pressing Talk to a person interrupts an in-progress assistant response and starts handover.
- W15: Keep raw product-search tool results out of streamed customer messages.
- W16: Show a clear order status, including whether it is being prepared, on the way or delivered.
- W17: Show an immediate visible result when a cancellation request succeeds or fails.

## 4. Acceptance criteria
- W1-a: Given a customer enters invalid login details, when the response is a failure, then the screen shows the login message.
- W2-a: Given a customer sends a message, when the reply is pending, then Send is disabled and typing is visible.
- W3-a: Given a reply uses Refund policy, when the reply is displayed, then it answers the question without showing the page title or a citation.
- W4-a: Given a handover returns T-0001 open, when the reply is shown, then the ticket number and status are visible.
- W5-a: Given staff have replied to T-0001, when the customer opens My tickets, then the reply and status appear.
- W6-a: Given the customer presses Talk to a person, when the handover completes, then the ticket number and status appear.
- W7-a: Given a customer selects New chat, when the next message is sent, then the old chat history is not shown.
- W8-a: Given the page is opened at phone width, when the customer views the chat, then the controls and messages remain readable.
- W7-b: Given an active session, when the customer logs out, then the login screen is shown.
- W5-b: Given a customer has tickets, when My tickets opens, then each shows its number, status, summary and staff reply, and no internal notes.
- W6-b: Given the customer presses Talk to a person, when the request reaches the backend, then the handover reason is asked_for_human.
- W8-b: Given the page, when its content is inspected, then it contains no API key or secret.
- W8-c: Given the page needs data, when it makes a request, then the request goes to our backend and not to another service.
- W9-a: Given a visitor submits a valid name, phone number and area, when account creation succeeds, then the page confirms success and shows the assigned customer ID.
- W9-b: Given an account was created earlier, when the customer logs in with its customer ID and the phone's last four digits after an app restart, then login succeeds.
- W9-c: Given a phone number is already registered or the submitted details are invalid, when account creation is submitted, then a clear error appears and no duplicate account is created.
- W10-a: Given an assistant response takes time, when answer text is produced, then visible text appears progressively before the response is complete.
- W10-b: Given the customer types a message, when they press Enter without Shift, then the message is sent; Shift+Enter adds a newline.
- W11-a: Given an answer uses help pages, when the answer is shown, then it contains no source labels or citations.
- W12-a: Given a logged-in customer browses the catalogue, when they place an order with available products, then it appears in their order list with an ID, items, total and placed status.
- W12-b: Given an order belongs to another customer, when the current customer lists or changes it, then the order is not disclosed or changed.
- W12-c: Given a customer has products in the basket, when they change a quantity or remove a product before placing it, then the basket and total update; after placement, the submitted order is read-only.
- W12-d: Given an own order is placed, when its customer requests cancellation, then a staff cancellation ticket is created and the order is not reported as cancelled before staff action.
- W12-e: Given the customer opens Shop orders, when the list is shown, then only their own orders and current statuses appear.
- W13-a: Given customer C-101 asks `Can I get a refund for the damaged F-102 in QB-1001?`, when refund rules are checked, then the delivered day-1 fresh item qualifies for Rs 520 and the assistant reports the actual tool result.
- W14-a: Given a streamed answer is in progress, when the customer presses Talk to a person, then the stream is cancelled and the handover request is sent.
- W15-a: Given product lookup returns structured product data, when the answer streams, then only the assistant's customer-facing response appears.
- W16-a: Given an order status is `out_for_delivery` or `delivered`, when the customer reviews it, then the site shows “On the way” or “Delivered”.
- W17-a: Given cancellation is requested, when the backend accepts or rejects it, then the page shows the ticket confirmation or a readable error.

## 5. Edge cases
- A failed login leaves the login screen visible.
- A failed chat request shows a readable error and restores Send.
- A reply without sources or a ticket does not display empty sections.
- A duplicate phone number cannot create a second account.

## 6. Not included
- Staff web pages, real payment processing and deployment are not included.

## 7. Questions and client answers
| Question | Client's answer |
|---|---|
| Which interfaces does the client allow? | Plain HTML and JavaScript served by FastAPI, or Next.js. This draft chooses the first option. |
| Where are staff tickets handled? | In the terminal. |

## 8. Change log
- v1: Draft based on the Phase 2 client brief and technical requirements.
- v2: Completed W5, W6 and W8 from the Phase 2 client brief.
- v3: Added persistent customer sign-up and later login.
- v4: Added concise streaming chat, interruption handover, source hiding, shop order management and deterministic refund guidance.
- v5: Hide streamed tool JSON, make the basket removable/editable before placement, show delivery statuses, and confirm cancellation results in the Shop.
