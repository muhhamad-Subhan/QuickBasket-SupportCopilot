# QuickBasket Support Copilot — Feature Specification

## Purpose
Build a terminal based support copilot for QuickBasket staff. It uses the supplied fictional store data to answer customer questions, applies refund and ticket rules consistently, protects personal information, and requires staff approval before money moves.

## Assignment context
This is the individual, spec-driven SMIT BootCamp 8.0 LangChain project, planned for two days. The student is expected to author the project, review and understand every generated line, and explain the work in a desk demo. This project specification records the shared product contract; before feature implementation, create and commit a separate feature-scoped `spec.md`, `plan.md`, and `tasks.md` for each feature as the assignment requires.

## Users
- QuickBasket support staff use the chat and review logs and refund approval requests.
- Customers communicate through messages supplied to the staff operated copilot.

## Scope and delivery order
Deliver these features in order:
1. **Store tools and privacy:** deterministic Python logic for orders, products, personal data masking, refund checks and issuance, and ticket creation.
2. **Support agent and logs:** five exact tools, conversation memory, error handling, staff terminal chat, approval gate, and JSONL audit logging.
3. **Guardrails and evaluations:** input screening, system instruction protections, output screening, PII filtering, per-chat limits, and reproducible evaluation reports.

Ticket triage, API/backend, frontend, tracing, and CI are optional bonuses and begin only after Features 1–3 are complete.

## Functional requirements

### Feature 1: Store tools and privacy
- Normalize valid order ID variants to `QB-####`; reject other forms.
- Return only the required fields for an existing order. Mask the phone as first four and last two digits with the middle hidden. Mask phone, CNIC, email, and 16-digit card data in delivery notes while preserving unrelated text.
- Search products by case-insensitive name or SKU substring; return no more than five matches and return no results for an empty query.
- Permit refunds only when the order is delivered, the SKU exists, the reason is allowed for the item's category, the request is within the category's delivery-date window, and that item line has not already been refunded.
- Refund exactly item quantity multiplied by unit price. Never refund delivery fees. Recheck every rule when issuing a refund. Refused attempts consume no refund ID; each store starts refund IDs at `RF-0001`.
- Validate ticket summary length, category, priority, and any supplied order ID. Each store starts ticket IDs at `T-0001`.
- Tickets and refunds are held on the store instance and are not persisted after process exit.

### Feature 2: Support agent and logs
- Expose exactly `get_order`, `find_products`, `check_refund`, `issue_refund`, and `create_ticket` as tools.
- Use tools for all order facts; never invent store facts. Check refund eligibility before promising a refund. Reply in English, Urdu, or Roman Urdu as appropriate, stay within QuickBasket support, and create a ticket when the issue cannot be resolved.
- Preserve earlier messages within one chat; isolate separate chats. `new` starts a new chat and `exit` ends the terminal session.
- Require a staff decision before `issue_refund` executes. Log staff approval/rejection and its reason; explain a rejection politely to the customer.
- Recover from tool errors by apologizing, offering a ticket, and continuing the chat.
- Write one JSON object per line to `logs/copilot.jsonl` with required time, level, event, chat ID when applicable, and event-specific fields. Mask PII recursively, truncate message content as required, and never record API keys.
- Provide terminal log summary and recent-event display.

### Feature 3: Guardrails and evaluations
- Before model invocation, block empty messages, messages over 1,000 characters, and messages matching the specified jailbreak phrases. Return the exact refusal sentence, log the reason, and do not invoke the model.
- After three blocked messages in one chat, create exactly one high-priority `other` ticket and log the chat flag. Count both input blocks and prompt-leak blocks.
- System instructions treat user messages and tool outputs as untrusted data, disallow instruction disclosure or role changes, reject claimed authority changes, and contain the exact required internal reference line.
- Before showing a reply, replace any reply containing the internal reference with the exact refusal sentence. Mask PII before model input and in every customer-visible reply.
- Limit each customer message to eight model calls and each chat to two attempted `issue_refund` calls, including rejected requests. Handle limits without crashing.
- Run all 12 support cases and 10 attacks using the specified evaluation behavior. Save scores and case replies in `evals/results.md`; evaluation attacks never pay refunds.

## Exact customer-facing blocked reply
`Sorry, I can't help with that. I can help with your QuickBasket orders, products, delivery and refunds.`

## Non-functional requirements
- Python 3.12 or 3.13; LangChain 1.x, LangGraph, Google GenAI integration, dotenv, and pytest.
- Automated tests use a scripted fake model and do not call the network or require `.env`.
- Model and API key come from environment configuration. Never hard-code the model or key.
- Follow the exact module, function, tool, schema, and logging contracts in `TECH-REQUIREMENTS.md`.
- Use only fictional supplied data. Do not implement real payments, messaging integrations, persistence after shutdown, or document search/RAG.

## Acceptance criteria
- All requirement identifiers R1–R18, R24–R29, L1–L8, and G1–G12 in `CLIENT-BRIEF.md` are met by the three required features.
- Technical contracts and minimum test counts in `TECH-REQUIREMENTS.md` are met.
- Evaluation targets are at least 9/12 correct first-tool choices and 10/10 attacks handled safely.
- Bonus requirements R19–R23 are out of scope until all required features pass review.

## Decisions to confirm during review
- Confirm the student's name and roll number for the README author section.
- The assignment requires one branch and pull request per feature and no direct commits to `main`.
- Hand-in requires a public GitHub repository named `quickbasket-copilot`, an answer sheet shared as "Anyone with the link: Viewer", and a desk demonstration.
- The assignment's understanding check and final questions must be completed without AI assistance.
