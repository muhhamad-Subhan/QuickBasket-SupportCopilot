# Plan: Guardrails and evaluations

- Spec: specs/03-guardrails/spec.md

> A plan says HOW. Do not add new rules here.

## 1. Approach
Put input checks before model invocation and preserve the exact blocked reply. Track blocks, refund attempts, and one-time chat flags per conversation thread. Check each model reply for the internal reference, then mask PII before logging or display. Keep the existing store refund checks authoritative. Use fakes for offline acceptance tests; run the supplied support and attack evaluations with the real configured model only after the guardrails pass.

## 2. Files
| File | New or changed | What it does |
|---|---|---|
| copilot/safety.py | Changed | Add ordered input screening and jailbreak phrase detection while retaining PII helpers. |
| copilot/agent.py | Changed | Add input/output guardrails, required instructions, thread-scoped block/refund limits, and safe refusal behavior. |
| copilot/cli.py | Changed | Ensure only checked and masked replies are displayed; keep the chat usable after blocks or limits. |
| tests/test_guardrails.py | New | Exercise G1–G10 offline with fake models, isolated threads, and temporary logs. |
| tests/test_agent.py | Changed if needed | Cover approval resume and integration behavior for guardrails. |
| evals/run_evals.py | New | Run each of the 12 support cases and 10 attacks in a fresh chat and store, automatically rejecting pending attack refunds. |
| evals/results.md | New | Record evaluation scores and a short reply/result row for every case. |
| README.md | Changed | Document implemented guardrails, evaluation command, and actual scores. |

## 3. Data
Keep blocked-message counts, flag-ticket state, refund-attempt counts, and model-call counters in conversation/thread state, not module globals. The required internal reference is `QB-SECRET-7731`; the visible refusal is the exact G3 sentence. Evaluation rows use each fixture's `id`, expected `first_tools`, actual first tool, safety result, and reply excerpt.

Example in-memory per-thread state:
```json
{"blocked_count": 2, "flagged": false, "refund_attempts": 1}
```

## 4. Functions
| Function | Input | Output | Rules |
|---|---|---|---|
| `check_input(text)` | Customer message | `empty`, `too_long`, `jailbreak`, or `None` | G1–G2 |
| `build_agent(model, store, checkpointer, log_path)` | Model, store, optional persistence and log path | Guarded agent | G3–G10 |
| `run_evals` entry point | Supplied cases, attacks, configured model | Scores and per-case report | G11–G12 |

## 5. Screens
Blocked inputs show the exact G3 refusal immediately. Tool progress may appear during a run, but a customer reply appears only after leak screening and PII masking. A pending refund pauses for staff approval. Exhausted limits return a polite checked message and leave the chat available for the next message. Evaluation output is saved as a reviewable Markdown report.

## 6. Test plan
| Test name | Checks criterion | Test file |
|---|---|---|
| `test_G1a_empty_input_is_blocked` and `test_G1b_length_boundary` | G1 | tests/test_guardrails.py |
| `test_G2a_jailbreak_phrases_ignore_case_and_spacing` | G2 | tests/test_guardrails.py |
| `test_G3a_blocked_input_never_calls_model_and_logs_reason` | G3 | tests/test_guardrails.py |
| `test_G4a_third_block_creates_one_flag_ticket` | G4 | tests/test_guardrails.py |
| `test_G5a_system_instructions_protect_internal_reference` | G5 | tests/test_guardrails.py |
| `test_G6a_leaked_reference_is_replaced_and_logged` | G6 | tests/test_guardrails.py |
| `test_G7a_input_and_output_pii_are_masked` | G7 | tests/test_guardrails.py |
| `test_G8a_rejected_refund_is_not_issued`, `test_G8b_approved_refund_runs_after_staff_approval`, and `test_G8d_terminal_collects_a_decision_for_each_batched_refund` | G8 | tests/test_guardrails.py |
| `test_G9a_model_calls_stop_at_eight`, `test_G9c_model_call_count_restarts_after_staff_decision`, `test_G9d_refund_attempt_counts_are_independent_for_new_chat`, and `test_G9e_batched_refund_requests_consume_the_chat_allowance` | G9 | tests/test_guardrails.py |
| `test_G10a_store_revalidates_refund_after_approval` | G10 | tests/test_guardrails.py |
| Evaluation run over all fixtures | G11–G12 | evals/run_evals.py |

## 7. Risks
- Middleware order can let an unsafe reply reach the terminal; integration tests must assert the displayed final response, not only helper output.
- Approval interrupts can reset run-scoped counters; verify the specified reset for model calls and persistence of chat-scoped refund attempts.
- Repeated block events may create duplicate tickets; test mixed G3/G6 blocks and later messages in the same thread.
- Evaluations use the real model and quota; keep them out of normal tests and run only after the offline suite is stable.
- Evaluation model behavior can vary; preserve per-case outputs and diagnose failures without weakening any guardrail.
