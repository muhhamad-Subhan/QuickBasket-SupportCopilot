# Plan: Support chat agent and logs

- Spec: specs/02-support-chat/spec.md

> A plan says HOW. Do not add new rules here.

## 1. Approach
Wrap the existing store operations as the five agent tools. Build the chat with LangChain 1.x and a separate conversation ID per session. Add staff refund decisions, event logging and terminal commands. Use the fake model for automated tests.

## 2. Files
| File | New or changed | What it does |
|---|---|---|
| copilot/agent.py | New | Build the agent and connect store operations, instructions and conversation state. |
| copilot/logs.py | New | Write events and summarize log counts. |
| copilot/cli.py | New | Run chat, staff decisions and log commands. |
| tests/test_agent.py | New | Check tool use, conversation memory and staff decisions with the fake model. |
| tests/test_logs.py | New | Check event format, counts and recent events. |
| tests/fakes.py | Changed if needed | Supply scripted responses for offline tests. |
| README.md | Changed | Document commands when the feature is complete. |

## 3. Data
Each chat has its own identifier and message history. Each event has a time, level, event name and chat identifier when applicable. Example event: time 2026-12-21T10:00:00, level INFO, event message_in, thread_id chat-1, chars 18.

## 4. Functions
| Function | Input | Output | Rules |
|---|---|---|---|
| build_agent | model, store, optional checkpointer and log path | Chat agent | R24–R26, R28–R29 |
| log_event | path, event, level and fields | Recorded event | L1–L6 |
| summarize_logs | path | Event counts | L7 |
| Chat command | Staff messages and refund decisions | Replies and tool progress | R27–R28 |
| Logs command | Optional number of recent events | Summary or recent events | L8 |

## 5. Screens
The terminal accepts messages, new and exit. It shows tool progress while the agent works. For a refund request it displays the details and asks staff to approve or reject with a reason before continuing.

## 6. Test plan
| Test name | Checks criterion | Test file |
|---|---|---|
| test_R24a_order_tool | R24-a | tests/test_agent.py |
| test_R24c_exact_tools | R24-c | tests/test_agent.py |
| test_R24b_staff_decision | R24-b | tests/test_agent.py |
| test_R25a_order_facts | R25-a | tests/test_agent.py |
| test_R25b_no_false_promise | R25-b | tests/test_agent.py |
| test_R25c_ticket_for_unresolved_issue | R25-c | tests/test_agent.py |
| test_R25d_language | R25-d | tests/test_agent.py |
| test_R26a_chat_memory | R26-a | tests/test_agent.py |
| test_R26b_new_chat | R26-b | tests/test_agent.py |
| test_R27a_tool_progress | R27-a | tests/test_agent.py |
| test_R27b_chat_commands | R27-b | tests/test_agent.py |
| test_R28a_tool_failure | R28-a | tests/test_agent.py |
| test_R29a_model_setting | R29-a | tests/test_agent.py |
| test_L1a_json_lines | L1-a | tests/test_logs.py |
| test_L2a_event_fields | L2-a | tests/test_logs.py |
| test_L3a_event_levels | L3-a | tests/test_logs.py |
| test_L4a_pii_masked_in_logs | L4-a | tests/test_logs.py |
| test_L4b_api_key_excluded | L4-b | tests/test_logs.py |
| test_L4c_message_truncated | L4-c | tests/test_logs.py |
| test_L5a_tool_details | L5-a | tests/test_logs.py |
| test_L6a_staff_decision | L6-a | tests/test_logs.py |
| test_L7a_summary | L7-a | tests/test_logs.py |
| test_L8a_recent_events | L8-a | tests/test_logs.py |

## 7. Risks
- A new chat might inherit history; check separate chat IDs in offline tests.
- A rejected refund might be issued; test both staff decisions and the store records.
- A tool error might stop the session; test a second message after the error.
- Log counts might differ from events; compare summaries with a small known log.
- Logging must mask nested text fields and omit API keys; test structured arguments as well as message text.
