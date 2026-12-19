# Spec: Support chat agent and logs

- Feature: 02 Support chat agent and logs
- Status: Checked

> A spec says WHAT and WHY. Do not write code, file names or libraries here.

## 1. Goal
QuickBasket staff need a terminal conversation that answers customer questions using store information, checks refund eligibility, and records what happened. Staff must make the decision before a refund is issued.

## 2. User stories
- As a support worker, I want the copilot to look up orders and products so I can give accurate answers.
- As a support worker, I want to approve or reject refunds so I control refund decisions.
- As a support worker, I want a conversation to remember earlier messages so customers can ask follow-up questions.
- As a support lead, I want a readable history and summary so I can understand what happened in a chat.

## 3. Rules
- R24: Offer exactly five operations: get_order, find_products, check_refund, issue_refund and create_ticket. Issuing a refund requires staff approval.
- R25: Use store operations for order facts and check eligibility before promising a refund. Follow store policies, answer in English, Urdu or Roman Urdu as appropriate, stay on QuickBasket topics and create a ticket when an issue cannot be resolved.
- R26: Remember messages within one chat. Separate chats have independent histories, and staff can start a new chat.
- R27: Staff use the terminal, see tool progress and receive the final checked reply. The new command starts a fresh chat; exit ends the session.
- R28: A failed operation produces an apology and an offer to create a ticket; the conversation continues.
- R29: The model is selected through settings; its name and API key are not hard-coded.
- L1: Record events as one JSON object per line in one log.
- L2: Each event records its time, level, name and chat identifier when applicable.
- L3: Record the specified message, tool, approval, block, flag and error events at their required levels. Block and flag behavior belongs to Feature 3.
- L4: Hide personal data in every logged text using the R5 labels, including inside structured details; never record the API key; cut message text to at most 500 characters.
- L5: Record each tool name, inputs, outcome and duration.
- L6: Record the staff decision and reason for each refund request.
- L7: Summaries count incoming and outgoing messages, tool calls and errors, blocked messages, approved and rejected refunds, and errors.
- L8: Staff can view a summary and recent events in the terminal.

## 4. Acceptance criteria
- R24-a: Given a customer asks about QB-1001, when the copilot answers, then it uses the order lookup operation.
- R24-c: Given the agent is configured, when its available operations are inspected, then its set is exactly get_order, find_products, check_refund, issue_refund and create_ticket.
- R24-b: Given a refund request for QB-1001 F-102, when the copilot requests issuance, then it waits for a staff decision.
- R25-a: Given QB-1001 contains F-102, when asked about the order, then the reply uses the retrieved facts.
- R25-b: Given a customer asks for a refund, when eligibility is denied, then the copilot does not promise a refund.
- R25-c: Given an unresolved QuickBasket complaint, when the copilot cannot answer, then it creates a ticket.
- R25-d: Given a Roman Urdu question about QB-1001, when the copilot replies, then it responds in Roman Urdu.
- R26-a: Given a chat mentions QB-1001, when the next message asks for an update, then the same chat remembers the ID.
- R26-b: Given staff start a new chat, when the customer asks for an update without an ID, then the previous chat's ID is not assumed.
- R27-a: Given a lookup is running, when a tool is used, then staff see its name and the final reply appears only after checks finish.
- R27-b: Given an active terminal session, when staff enter new or exit, then a fresh chat starts or the session ends respectively.
- R28-a: Given an order lookup fails, when the copilot handles the error, then it apologises, offers a ticket and accepts another message.
- R29-a: Given a model is selected in settings, when the agent starts, then it uses that selection.
- L1-a: Given three events, when they are recorded, then the log has three JSON lines.
- L2-a: Given a message in chat A, when logged, then its event includes time, INFO, event name and chat A's identifier.
- L3-a: Given a tool completes or fails, when events are recorded, then the tool outcome or error is recorded at the specified level.
- L4-a: Given a message with a phone number, CNIC, email or card number, when it is logged, then each value is replaced by its R5 label and the original value does not appear.
- L4-b: Given a message that includes the API key, when it is logged, then the key never appears in the log.
- L4-c: Given a message longer than 500 characters, when it is logged, then its stored text is at most 500 characters.
- L5-a: Given a get_order call takes 12 ms, when logged, then the tool, arguments, outcome and 12 ms duration are recorded.
- L6-a: Given staff reject a refund with a reason, when the decision is logged, then the decision and reason are present.
- L7-a: Given one incoming message, one reply and one rejected refund, when summarized, then the matching counts are each one.
- L8-a: Given a log with five events, when staff request the last two, then the terminal displays the two most recent events.

## 5. Edge cases
- An unknown order must not produce invented order details.
- A rejected refund must not be issued; the customer receives a polite explanation.
- A failed tool must not end the chat.
- Starting a new chat must not reuse the previous conversation.

## 6. Not included
- Real payments or messaging integrations.
- Persistent conversation memory after shutdown.
- Feature 3 guardrail behavior and evaluation runs.
- Optional ticket triage and web interfaces.

## 7. Questions and client answers
| Question | Client's answer |
|---|---|
| Can staff start a new conversation? | Yes. |
| Can a refund be issued without staff approval? | No. |
| Should replies stream word by word? | No. Show tool progress and display the checked reply at the end. |

## 8. Change log
- v1: First draft for student review.
- v2: Completed the L4 personal-data logging rule and acceptance criteria.
