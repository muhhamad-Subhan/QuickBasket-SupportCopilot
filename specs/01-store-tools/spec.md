# Spec: Store tools and privacy

- Feature: 01 Store tools and privacy
- Status: Checked

> A spec says WHAT and WHY.

## 1. Goal
Support staff need reliable order and product information, consistent refund decisions, and tickets for issues requiring follow-up. Store rules must work independently of the AI.

## 2. User stories
- As a support worker, I want to find an order from common ID formats so I can answer delivery questions.
- As a support worker, I want to search products and see availability so I can answer product questions.
- As a support worker, I want refund eligibility and amounts checked consistently so customers receive fair decisions.
- As a support worker, I want to create tickets so unresolved issues can be followed up.

## 3. Rules
- R1: Accept the specified variations of a four-digit QuickBasket order ID and return the canonical form; reject invalid IDs.
- R2: Return the required order details and item details for an existing order; return no order for an unknown ID.
- R3: Phone Number Masking
    - Never display a complete phone number.
    - Display only the first 4 and last 2 digits.
    - Replace all middle digits with asterisks (*).
    - Example: 03001234567 → 0300-*****67.
- R4: Delivery Notes Privacy
    - Delivery notes are written by customers.
    - Before displaying a delivery note to anyone, sanitize it using the R5 rules.
    - Personal information must never appear in its original form.
- R5: Personal Data Masking
    - Replace Pakistani phone numbers with [PHONE].
    - Replace CNIC numbers (12345-1234567-1) with [CNIC].
    - Replace email addresses with [EMAIL].
    - Replace 16-digit card numbers with [CARD].
    - Support phone numbers and card numbers with spaces or dashes.
    - Keep all other content exactly unchanged, including words, prices and order IDs.
    - Preserve the original order of the text.
- R6: Search product names or SKUs by case-insensitive substring; return at most five results, including price and stock status. An empty query returns none.
- R7: Only delivered orders qualify for refunds.
- R8: The requested SKU must belong to the order; SKU matching ignores case.
- R9: Accept only damaged, wrong_item, missing, expired, not_working and changed_mind. Accept case differences and spaces or hyphens in place of underscores.
- R10: Damaged, wrong_item and missing apply to every category. Expired applies to fresh and grocery; not_working to electronics; changed_mind to grocery and household.
- R11: Delivery day is day 0. Fresh items qualify through day 1; other categories through day 7.
- R12: Refund quantity times unit price for the item line, excluding delivery fees.
- R13: An item line can be refunded only once.
- R14: Recheck all rules when issuing a refund. Successful refunds receive sequential RF numbers; refused attempts consume no number.
- R15: Tickets require a summary of 1–200 characters, valid category and priority, and an existing order if an ID is supplied.
- R16: Categories are order_status, refund, delivery_problem, product_question, complaint and other. Priorities are low, normal, high and urgent.
- R17: Successful tickets receive sequential T numbers starting at T-0001.
- R18: Each store starts with its own empty ticket and refund lists.

## 4. Acceptance criteria
- R1-a: Given QB-1001 exists, when the lookup uses #qb-1001, then it resolves to QB-1001.
- R1-b: Given a three-digit ID QB-101, when it is normalized, then it is rejected.
- R2-a: Given QB-1001, when it is retrieved, then the result includes delivered status, delivery date 2026-12-20, F-102 quantity 2 at Rs 260, G-201 quantity 1 at Rs 2350, fee Rs 150 and total Rs 3020, plus the other required order and item fields.
- R2-b: Given QB-9999 is absent, when it is requested, then no order is returned.
- R3-a: Given the customer phone 03001234567, when it is displayed, then it shows 0300-*****67 and the complete number never appears.
- R4-a: Given a delivery note that contains a phone number, when the note is displayed, then the number is replaced using R5 and the original number does not appear.
- R5-a: Given text with a Pakistani phone number, a CNIC, an email address and a 16-digit card number, when it is masked, then they become [PHONE], [CNIC], [EMAIL] and [CARD].
- R5-b: Given text with words, prices and order IDs but no personal data, when it is masked, then the text is exactly unchanged.
- R5-c: Given phone, CNIC or card numbers written with spaces or dashes, when they are masked, then they are still replaced.
- R6-a: Given F-102 is Fresh milk (1 litre), when searching for MILK, then the result includes F-102 with price Rs 260 and in-stock status.
- R6-b: Given the product catalogue, when the query is empty, then no products are returned; when a broad query matches more than five products, then at most five are returned.
- R7-a: Given QB-1005 is out_for_delivery, when a refund is requested for G-202, then it is refused.
- R8-a: Given QB-1001 contains F-102 and G-201, when G-202 is requested, then it is refused; when f-102 is requested, then it matches F-102.
- R9-a: Given QB-1001 contains G-201, when the reason is Wrong item, then it is recognized as wrong_item; when the reason is unknown, then it is refused.
- R10-a: Given QB-1015 contains grocery G-202, when changed_mind is requested, then the category allows it.
- R10-b: Given QB-1014 contains fresh F-103, when changed_mind is requested, then the category rejects it.
- R10-c: Given QB-1008 contains electronics E-403, when not_working is requested, then the category allows it; expired is rejected.
- R10-d: Given QB-1004 contains household H-301, when expired is requested, then the category rejects it; damaged, wrong_item and missing are allowed.
- R11-a: Given QB-1001 F-102 was delivered on 2026-12-20, when today is 2026-12-21, then day 1 is eligible for an allowed reason; on 2026-12-22, day 2 is refused.
- R11-b: Given QB-1003 E-401 was delivered on 2026-12-14, when today is 2026-12-21, then day 7 is eligible for damaged; on 2026-12-22, day 8 is refused.
- R11-c: Given QB-1008 E-403 was delivered on 2026-12-21, when damaged is requested that day, then day 0 is eligible.
- R12-a: Given QB-1001 F-102 has quantity 2 at Rs 260, when an eligible refund is checked, then the amount is Rs 520 with no delivery fee.
- R13-a: Given F-102 on QB-1001 was refunded, when the same line is requested again, then the second refund is refused.
- R14-a: Given an eligible check for QB-1001 F-102, when the line has already been refunded before issuance, then issuance refuses it after rechecking.
- R14-b: Given a new store, when a refund is refused and then an eligible refund is issued, then the successful refund is RF-0001 and the next successful one is RF-0002.
- R15-a: Given QB-1001 exists, when a valid summary, refund category, normal priority and that ID are submitted, then a ticket is created.
- R15-b: Given QB-9999 does not exist, when a ticket references it, then creation is refused. Summaries of 1 and 200 characters are accepted; 0 and 201 are refused.
- R16-a: Given a ticket for QB-1001, when category order_status and priority high are supplied, then both are accepted; an unlisted category or priority is refused.
- R17-a: Given a new store, when two valid tickets are created, then their IDs are T-0001 and T-0002.
- R18-a: Given two new stores, when one creates a ticket and a refund for QB-1001, then the other still has empty ticket and refund lists.

## 5. Edge cases
- Invalid or unknown order IDs return no order.
- A refund check does not itself issue a refund.
- Different eligible lines in the same order can be refunded separately.
- An optional ticket order ID may be omitted.

## 6. Not included
- AI chat, model calls, and staff terminal commands.
- Persistent storage, real payments and external integrations.

## 7. Questions and client answers
| Question | Client's answer |
|---|---|
| Is delivery day counted as day 1? | No, it is day 0. |
| Is the delivery fee refunded? | No. |
| Are tickets shared between store instances? | No. |

## 8. Change log
- v1: First draft; privacy criteria require student completion.
