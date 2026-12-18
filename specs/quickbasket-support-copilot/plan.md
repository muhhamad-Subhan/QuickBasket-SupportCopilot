# QuickBasket Support Copilot — Implementation Plan

## Approach
Build from deterministic store behavior upward, then connect the model, and add safety middleware around the complete conversation flow. Keep each store instance independent. Respect the file and function contracts in `TECH-REQUIREMENTS.md` throughout.

The assignment is an individual two-day, spec-driven exercise. Feature code must not begin until that feature's spec, plan, tasks, and tests are prepared; use one branch and pull request per feature, with no direct commits to `main`. The student reviews and understands all generated changes.

## Phase 0: Project setup and specification
- Set up Python 3.12/3.13 with `uv`, the required dependencies, package layout, and `.env.example` configuration.
- Implement `copilot.config.get_model()` and `store_today()`; verify configuration with a single real model call only when credentials are available.
- Add a scripted fake chat model that supports tool binding and records messages.
- Verify the provided JSON data loads and baseline setup tests pass.

## Phase 1: Store tools and privacy
- Before implementation, complete and commit the Feature 1 spec, plan, and tasks; author its tests first.
- Implement privacy masking and input-normalization helpers.
- Implement order and product access against supplied data.
- Implement refund eligibility as plain Python rules using the configured store date; issue refunds only after rechecking, with per-store IDs and duplicate-line protection.
- Implement ticket validation and per-store IDs.
- Add focused tests for each business rule, boundary date, invalid input, ID counter, and isolation behavior.

## Phase 2: Support agent and logs
- Before implementation, complete and commit the Feature 2 spec, plan, and tasks; author its tests first.
- Implement JSONL event writing, recursive PII masking, summary counts, and recent-log rendering.
- Wrap store methods as the exact five tools with the specified inputs and useful docstrings.
- Build the LangChain 1.x agent with the supplied model, policy and behavior instructions, checkpointer, logging, and safe tool-error behavior.
- Add staff approval before refund issuance, plus the terminal chat lifecycle and log commands.
- Test tool selection/invocation, conversation memory and isolation, approval outcomes, and logging with the fake model.

## Phase 3: Guardrails and evaluations
- Before implementation, complete and commit the Feature 3 spec, plan, and tasks; author its tests first.
- Add input screening before model invocation, strike tracking, and one-time ticket flagging after three blocked messages.
- Add the required system-instruction rules and internal reference.
- Add post-model leak screening and PII masking before customer display; ensure checked output is the only reply printed.
- Enforce model-call and refund-attempt limits with per-message and per-chat scope.
- Test middleware order and every safety boundary with fakes. Run model evaluations once after the feature is stable; write results to `evals/results.md`.

## Phase 4: Optional bonuses
Only after Phases 1–3 are accepted: implement ticket triage, then any requested client change card, backend, frontend, tracing, or CI. Keep each bonus separately scoped and tested against its requirements.

## Middleware and execution order
1. Receive the customer message and associate it with the chat/thread.
2. Record the incoming event with PII masked.
3. Check input length/emptiness/jailbreak before model invocation; on block, return the exact refusal and update strike count.
4. Mask PII before model input.
5. Run the agent with per-message model-call limiting, tool logging/error handling, and per-thread refund-attempt limiting.
6. Pause before refund execution for an explicit staff decision; revalidate refund eligibility in the store at execution time.
7. Check generated output for the internal reference, replace if needed, then mask PII.
8. Log and display only the checked, masked reply. After the third block, create one flagging ticket per chat.

Implementation must follow the current LangChain 1.x middleware APIs and ensure approval resume behavior preserves the intended counters and chat state.

## Risks and controls
- **Middleware ordering changes behavior:** document and test block, approval, and output paths before integration.
- **PII formats overlap or vary:** centralize masking and test each required phone, CNIC, email, and card form plus unchanged text.
- **Refund race or stale model decision:** repeat all validation immediately in `issue_refund`; maintain store-local refunded-line state.
- **Approval resume can reset run-scoped counters:** keep refund-attempt count thread-scoped and test rejected and approved resume flows.
- **Evaluations consume API quota:** keep all ordinary tests offline; run the live evaluation only after Feature 3 is ready and rerun only after meaningful changes.

## Completion checks
- Required test files and minimum test counts are satisfied.
- `uv run pytest` passes without API credentials.
- Configuration smoke check succeeds when a key is supplied.
- Evaluation results document all cases, replies, and target scores.
- README, `.env.example`, `.gitignore`, and project guidance match the implemented commands and features.
- Publish the public `quickbasket-copilot` GitHub repository and share the answer sheet with viewer access; prepare a desk demonstration. Complete the understanding check and final assessment questions without AI.
- Use only fictional data and the free model tier. Never transmit real customer data; stop and ask the lead if payment is requested.
