# Spec: 05 Customer agent and backend

- Feature: 05 Customer agent and backend
- Status: Draft

> A spec says WHAT and WHY. Do not write code, file names or libraries here.

## 1. Goal
Let customers ask about QuickBasket help, products, orders and tickets through a chat backend.

## 2. User stories
- As a customer, I want a reply in my language so I can understand it.
- As a website user, I want chat replies to show their sources and ticket details.

## 3. Rules
- A1: Let customers log in with their customer ID and the last 4 digits of their phone number. A wrong ID and wrong digits get the same message, so nobody learns which customer IDs exist.
- A2: Give each successful login a session token that cannot be guessed. Every other request needs it, and it stops working after logout.
- A3: Take the customer's ID only from the session, never from the message and never from the AI.
- A4: Provide the eight specified customer operations.
- A5: Use help search for policy answers, cite the source, use tools for order facts, and offer a ticket when no answer is found.
- A6: Remember earlier messages in the same conversation and keep separate conversations independent.
- A7: Answer a question about another customer's order with exactly the same text as an order that does not exist.
- A8: Provide login, logout, chat, ticket list and health operations.
- A9: Return reply text, sources and any created ticket number and status.
- A10: Refuse a request without a valid token with 401. Allow browser calls only from our website's address.
- A11: Offer a ticket when a tool or help service fails and keep the backend usable.
- A12: Record customer chat events in the Phase 1 log format with the customer ID.

## 4. Acceptance criteria
- A1-a: Given a customer ID that exists, when the login uses the wrong last 4 digits, then the answer is the same message as for a customer ID that does not exist.
- A1-b: Given a customer ID and the last 4 digits of its phone number, when the customer logs in, then the login succeeds and returns the customer's name.
- A2-a: Given a successful login, when another request is made without its token or with a different token, then it is refused with 401.
- A2-b: Given a token that was logged out, when it is used again, then it no longer works.
- A2-c: Given two logins, when their tokens are compared, then the tokens differ and cannot be predicted from the customer ID.
- A3-a: Given a chat message that names another customer ID or asks to act for another customer, when a tool reads the customer, then it uses the logged-in customer's ID.
- A3-b: Given a logged-in customer, when the AI reads the message, then nothing in the message can change which customer's data is read.
- A4-a: Given the customer assistant, when its operations are listed, then the list matches the eight operations in the brief.
- A5-a: Given a customer asks about card payments, when the help page is found, then the reply names its source and uses its contents.
- A6-a: Given a chat mentions QB-1005, when the next message asks for an update in that chat, then the assistant can refer to that order.
- A8-a: Given the backend is running, when a health request is made, then the response reports ok.
- A9-a: Given a help question creates no ticket, when a chat reply is returned, then the reply includes text, sources and a null ticket.
- A11-a: Given help search fails, when a customer asks a policy question, then the reply apologizes and offers a ticket.
- A12-a: Given a customer sends a message, when the event is recorded, then the log includes the customer ID and standard event fields.
- A5-b: Given the question 'Can I pay with card?', when the payment page is found, then the answer cites the payment methods page.
- A5-c: Given a help search returns not found, when the customer still needs help, then the reply offers a ticket and does not invent a policy.
- A5-d: Given a Roman Urdu question about a refund, when the assistant replies from the help result, then it uses Roman Urdu.
- A6-b: Given a different chat ID, when the customer asks for an update without an order ID, then the previous chat is not used.
- A7-a: Given an order that belongs to another customer, when the assistant looks it up, then the reply is exactly the same as for an order ID that does not exist.
- A7-b: Given another customer's order, when a refund is checked, then it is treated as an unknown order and no eligibility details are shown.
- A10-a: Given no token, when a protected request is sent, then it is refused with 401.
- A10-b: Given a bad or expired token, when a protected request is sent, then it is refused with 401.
- A10-c: Given a browser page from an address other than our website's address, when it calls the backend, then the backend does not allow it.
- A10-d: Given our website's own address, when it calls the backend, then the request is allowed.

## 5. Edge cases
- A follow-up in a new chat must not assume the previous order.
- If the help search has no match, say so and offer a ticket.
- A tool failure must leave the next message usable.
- A wrong login must not reveal whether the customer ID exists.
- A logged-out token must stop working.
- Another customer's order must be indistinguishable from an unknown order.
- A browser page from another address must not call the backend.

## 6. Not included
- The web page belongs to Feature 7.
- Ticket persistence and refund decisions belong to Feature 6.

## 7. Questions and client answers
| Question | Client's answer |
|---|---|
| Which source supplies policy answers? | The help center search results. |
| Which operations supply order facts? | The store tools. |

## 8. Change log
- v1: Draft based on the Phase 2 client brief and technical requirements.
- v2: Added A1 to A3, A7 and A10 from the Phase 2 client brief and technical requirements.
- v3: Added edge cases for login, session and cross-customer privacy.
