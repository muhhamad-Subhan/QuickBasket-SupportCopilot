# Tasks: Store tools and privacy

- Feature: 01 Store tools and privacy
- Status: Ready for review

## Task 1: Write business acceptance tests
- [x] Add offline tests for order lookup, products, refunds and tickets in `tests/test_store.py`.
- [x] Confirm the tests currently fail because the store module does not exist.
- [x] Student: complete the R3–R5 acceptance tests.

## Task 2: Order IDs and order lookup
- [x] Implement order ID normalization for R1.
- [x] Implement loading and lookup of existing orders for R2.
- [x] Check the R1 and R2 business tests.

## Task 3: Product search
- [x] Implement R6, including empty queries and the five-result limit.
- [x] Check the R6 tests.

## Task 4: Refund decisions
- [x] Implement R7–R12: order status, item membership, reasons, categories, dates and amounts.
- [x] Implement R13–R14: duplicate prevention, issuance checks and refund numbering.
- [x] Check refund tests, including day 0, 1, 2, 6, 7 and 8 boundaries.

## Task 5: Tickets and store state
- [x] Implement R15–R17 ticket validation and numbering.
- [x] Check R18: separate stores retain independent tickets and refunds.
- [x] Check ticket summary limits and invalid values.

## Task 6: Privacy
- [x] Student: complete R3–R5 and their acceptance tests.

## Task 7: Review
- [x] Run `uv run pytest tests/test_store.py` after implementation.
- [x] Run `uv run pytest` and review the results.
- [x] Review the feature against the spec, update task status and prepare the feature PR.
  - PR summary is ready in the hand-off message; the branch still needs to be committed and pushed.
