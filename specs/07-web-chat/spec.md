# Spec: 07 Customer web chat

- Feature: 07 Customer web chat
- Status: Draft

> A spec says WHAT and WHY. Do not write code, file names or libraries here.

## 1. Goal
Provide a phone-friendly web chat where customers can ask questions and follow tickets.

## 2. User stories
- As a customer, I want to see sources under answers so I can check them.
- As a customer, I want to see staff replies in My tickets.

## 3. Rules
- W1: Show a login screen with customer ID and last four phone digits, including a clear failure message.
- W2: Show the chat history, message box and Send button; disable Send and show typing while waiting.
- W3: Display the sources below each answer.
- W4: Display the ticket number and status when a ticket is created.
- W5: Provide a My tickets view with ticket number, status, summary and staff reply, never internal notes or other customers' tickets.
- W6: Provide a Talk to a person button that hands the chat to our team with reason asked_for_human.
- W7: New chat starts a fresh conversation and Log out ends the session.
- W8: Make the page usable at phone width, keep every API key and secret out of it, and let it talk only to our backend.

## 4. Acceptance criteria
- W1-a: Given a customer enters invalid login details, when the response is a failure, then the screen shows the login message.
- W2-a: Given a customer sends a message, when the reply is pending, then Send is disabled and typing is visible.
- W3-a: Given a reply includes Refund policy, when the reply is displayed, then the source appears under the answer.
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

## 5. Edge cases
- A failed login leaves the login screen visible.
- A failed chat request shows a readable error and restores Send.
- A reply without sources or a ticket does not display empty sections.

## 6. Not included
- Streaming replies, staff web pages and deployment are bonuses.

## 7. Questions and client answers
| Question | Client's answer |
|---|---|
| Which interfaces does the client allow? | Plain HTML and JavaScript served by FastAPI, or Next.js. This draft chooses the first option. |
| Where are staff tickets handled? | In the terminal. |

## 8. Change log
- v1: Draft based on the Phase 2 client brief and technical requirements.
- v2: Completed W5, W6 and W8 from the Phase 2 client brief.
