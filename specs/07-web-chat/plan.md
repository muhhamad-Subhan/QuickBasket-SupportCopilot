# Plan: 07 Customer web chat

- Spec: specs/07-web-chat/spec.md

> The plan describes how to meet the spec.

## 1. Approach
Provide a phone-friendly web chat where customers can ask questions and follow tickets. The page holds no secrets and talks only to the backend, which owns the keys and the session. Follow the Phase 2 technical contracts and keep the Phase 1 staff copilot working. Use supplied fictional data and offline fakes for automated checks.

## 2. Files
| File | New or changed | What it does |
|---|---|---|
| `web/` | `New` | `HTML, CSS and JavaScript for customer chat and tickets.` |
| `copilot/api.py` | `Changed` | `Serve the page and connect existing responses.` |
| `specs/07-web-chat/tasks.md` | `New` | `Track manual checks at desktop and phone widths.` |

## 3. Data
Keep the current conversation and displayed ticket list in the page state. A reply supplies text, sources and optional ticket details.

## 4. Functions
| Function | Input | Output | Rules |
|---|---|---|---|
| `GET /` | `None` | `Web chat page` | `W1–W8` |
| `POST /api/login` | `Customer ID and last4` | `Login response` | `W1` |
| `POST /api/chat` | `Chat ID and message` | `Reply, sources, ticket` | `W2–W4` |
| `GET /api/tickets` | `Current session` | `Ticket list` | `W5` |
| `POST /api/logout` | `Current session` | `ok` | `W7` |

## 5. Screens
Use a login view, chat view and My tickets view. Show typing while waiting, sources under answers and ticket status after handover. Make controls readable on a narrow screen.

## 6. Test plan
| Test name | Checks criterion | Test file |
|---|---|---|
| test_W1_acceptance | W1-a | Browser checklist in tasks.md |
| test_W2_acceptance | W2-a | Browser checklist in tasks.md |
| test_W3_acceptance | W3-a | Browser checklist in tasks.md |
| test_W4_acceptance | W4-a | Browser checklist in tasks.md |
| test_W5_acceptance | W5-a | Browser checklist in tasks.md |
| test_W6_acceptance | W6-a | Browser checklist in tasks.md |
| test_W7_acceptance | W7-a | Browser checklist in tasks.md |
| test_W8_acceptance | W8-a | Browser checklist in tasks.md |
| test_W7b_boundary | W7-b | Browser checklist in tasks.md |
| test_W5b_ticket_fields | W5-b | Browser checklist in tasks.md |
| test_W6b_handover_reason | W6-b | Browser checklist in tasks.md |
| test_W8b_no_secrets | W8-b | Browser checklist in tasks.md |
| test_W8c_backend_only | W8-c | Browser checklist in tasks.md |

## 7. Risks
- Check the acceptance criteria against the supplied brief before implementation.
- Use temporary storage and fakes for automated tests; keep Phase 1 tests passing.
- Never put a key or token in the page or in browser storage that the page does not need.
- A failed request must restore the Send button instead of leaving the chat stuck.
- Record manual evidence only after running the relevant checks.
