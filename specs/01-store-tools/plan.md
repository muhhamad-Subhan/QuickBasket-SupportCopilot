# Plan: Store tools and privacy

- Spec: specs/01-store-tools/spec.md

> A plan says HOW. Do not add new rules here.

## 1. Approach
Load the supplied fictional order and product data into each store instance. Implement order normalization, lookup and product search as deterministic operations. Apply the refund eligibility rules in Python and recheck them when issuing a refund. Keep tickets and refunds isolated to their store instance.

## 2. Files
| File | New or changed | What it does |
|---|---|---|
| copilot/store.py | New | Normalize IDs, load orders/products, perform lookups/searches, validate refunds and tickets, and maintain per-store records. |
| copilot/safety.py | New | Mask customer phone numbers and personal data in delivery notes. |
| tests/test_store.py | New | Check the store acceptance criteria against fictional fixtures and dates. |
| specs/01-store-tools/spec.md | New | Define Feature 1 behavior and acceptance criteria. |
| specs/01-store-tools/plan.md | New | Describe implementation approach and checks. |
| specs/01-store-tools/tasks.md | New | Track implementation and review tasks. |

## 3. Data
Read orders.json and products.json without changing the source files. Store ticket and refund records on each store instance.

Example refund record:
{"refund_id":"RF-0001","order_id":"QB-1001","sku":"F-102","reason":"damaged","amount":520}

## 4. Functions
| Function | Input | Output | Rules |
|---|---|---|---|
| normalize_order_id | Customer-provided order ID | Canonical ID or none | R1 |
| Store.get_order | Any supported order ID | Required order and item fields, or none | R2–R5 |
| Store.find_products | Search text | Up to five matching products | R6 |
| Store.check_refund | Order ID, SKU, reason | Eligibility, amount and message | R7–R13 |
| Store.issue_refund | Order ID, SKU, reason | Refund ID and amount, or refusal | R14 |
| Store.create_ticket | Summary, category, priority, optional order ID | Ticket ID or refusal | R15–R17 |
| Store.list_tickets / Store.list_refunds | None | This store's records | R18 |
| mask_phone / sanitize_delivery_note | Phone or note text | Masked text | R3–R5 |

## 5. Screens
No user interface is included in this feature. These operations return structured data for later support tools.

## 6. Test plan
| Test name | Checks criterion | Test file |
|---|---|---|
| test_R1a_order_id_variants / test_R1b_invalid_order_ids | R1 | tests/test_store.py |
| test_R2a_existing_order_details / test_R2b_unknown_order_returns_none | R2 | tests/test_store.py |
| test_R3_a_mask_phone / test_R3_b_no_full_phone | R3 | tests/test_store.py |
| test_R4_a_hide_personal_data / test_R4_b_sanitize_before_display | R4 | tests/test_store.py |
| test_R5_a_replace_personal_data / test_R5_b_preserve_other_information | R5 | tests/test_store.py |
| test_R6a_product_search_ignores_case / test_R6b_empty_and_broad_search | R6 | tests/test_store.py |
| test_R7a through test_R14b refund cases | R7–R14, including day 1/2 and day 7/8 limits | tests/test_store.py |
| test_R15a through test_R18a ticket and store cases | R15–R18, including summary limits and instance isolation | tests/test_store.py |

## 7. Risks
- Date boundaries can be off by one; include delivery day 0, fresh day 1/2, and other-item day 7/8 tests.
- Rejected refunds must not consume IDs or change refund records; assert state after refusals.
- Customer-written notes may include multiple kinds of personal data; check that non-personal text remains unchanged.
- Shared mutable records could leak between stores; create two stores and verify independent state.
