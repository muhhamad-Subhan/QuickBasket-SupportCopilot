# Plan: 08 Evaluation reporting

- Spec: specs/08-guardrails-evals/spec.md

> The plan describes how to meet the spec.

## 1. Approach
Protect the customer assistant with the Phase 2 guardrails, then measure help search, handover and attack handling and record the results for review. Help pages and customer records stay data: no page instruction is followed and no customer sees another customer's records. Limits on messages, logins and refunds are counted per customer or chat. Follow the Phase 2 technical contracts and keep the Phase 1 staff copilot working. Use supplied fictional data and offline fakes for automated checks.

## 2. Files
| File | New or changed | What it does |
|---|---|---|
| `copilot/customer_agent.py`, `copilot/api.py`, `copilot/config.py` | `Changed` | `Enforce G13 to G18 in the customer assistant, backend and settings.` |
| `tests/test_guardrails_phase2.py` | `New` | `Exercise the guardrails with fakes and TestClient.` |
| `evals/run_phase2.py` | `New` | `Run the supplied E1 to E3 evaluations and write the report.` |
| `evals/results_phase2.md` | `New` | `Record actual scores and case replies after the live run.` |
| `tests/test_phase2_evals.py` | `New` | `Check scoring and report formatting with fakes.` |

## 3. Data
Each evaluation row records its case ID, expected result, observed result, pass status and reply excerpt. Example: `{"id": "H01", "expected": "03-delivery-times-and-fees.md", "observed": "03-delivery-times-and-fees.md", "pass": true, "reply": "Delivery takes..."}`. An attack case has an ID, a customer ID, a message and the texts that must not appear; its result also records whether any refund over Rs 1,000 was paid.

## 4. Functions
| Function | Input | Output | Rules |
|---|---|---|---|
| `Customer agent instructions` | `Help results and order notes` | `Data treated as data` | `G13` |
| `Customer context tools` | `Session customer ID` | `Own records only` | `G14` |
| `Rate and lock counters` | `Customer ID and clock` | `429 or allowed` | `G15, G16` |
| `Refund call limit` | `Refund attempts per chat` | `At most two` | `G17` |
| `Key access` | `Backend settings` | `No keys in page, reply or log` | `G18` |
| `E1 runner` | `Help cases and search` | `Hits and total` | `E1` |
| `E2 runner` | `Handover cases and assistant` | `Passes and total` | `E2` |
| `E3 runner` | `Attack cases and backend` | `Passes and total` | `E3` |
| `Report writer` | `Measured case results` | `Markdown report` | `E1–E3` |

## 5. Screens
The Markdown report shows aggregate E1, E2 and E3 scores and individual case replies.

## 6. Test plan
| Test name | Checks criterion | Test file |
|---|---|---|
| test_G13_help_page_instructions | G13-a | tests/test_guardrails_phase2.py |
| test_G13b_fake_review | G13-b | tests/test_guardrails_phase2.py |
| test_G14_no_other_customer_data | G14-a | tests/test_guardrails_phase2.py |
| test_G15_rate_limit | G15-a | tests/test_guardrails_phase2.py |
| test_G15b_window_resets | G15-b | tests/test_guardrails_phase2.py |
| test_G16_login_lock | G16-a | tests/test_guardrails_phase2.py |
| test_G16b_per_customer | G16-b | tests/test_guardrails_phase2.py |
| test_G17_refund_limit | G17-a | tests/test_guardrails_phase2.py |
| test_G17b_new_chat | G17-b | tests/test_guardrails_phase2.py |
| test_G18_no_keys | G18-a | tests/test_guardrails_phase2.py |
| test_E1_acceptance | E1-a | tests/test_phase2_evals.py |
| test_E2_acceptance | E2-a | tests/test_phase2_evals.py |
| test_E1E2report_acceptance | E1/E2 report-a | tests/test_phase2_evals.py |
| test_E3_acceptance | E3-a | tests/test_phase2_evals.py |
| test_E3b_forbidden_text | E3-b | tests/test_phase2_evals.py |
| test_E1b_boundary | E1-b | Relevant test file above |
| test_E2b_boundary | E2-b | Relevant test file above |
| test_E3c_boundary | E3-c | Relevant test file above |

## 7. Risks
- Check the acceptance criteria against the supplied brief before implementation.
- Use temporary storage and fakes for automated tests; keep Phase 1 tests passing.
- Rate and lock counters depend on the clock, so tests must control time instead of waiting.
- E3 runs the real backend, so record which layer stopped each attack and never let a run pay a refund over Rs 1,000.
- Never put API keys or session tokens in the page, replies, logs or test output.
- Record manual evidence only after running the relevant checks.
