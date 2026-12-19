# Tasks: Support chat agent and logs

- Plan: specs/02-support-chat/plan.md
- Status: Done

> Each task takes 30 minutes or less. Write tests before code. Tick only after checks pass.

- [x] 1 (R24–R29): Write offline agent acceptance tests. | Files: tests/test_agent.py | Done when: tests describe tool use, decisions, memory, commands, errors and settings.
- [x] 2 (L1–L8): Write offline log acceptance tests. | Files: tests/test_logs.py | Done when: event format, counts and recent events have tests.
- [x] 3 (L1–L3, L5–L8): Add event writing and summaries. | Files: copilot/logs.py | Done when: corresponding log tests pass.
- [x] 4 (R24–R25): Connect the five store operations and support behavior. | Files: copilot/agent.py | Done when: tool and response tests pass.
- [x] 5 (R24, L6): Add staff refund decisions and record outcomes. | Files: copilot/agent.py, copilot/cli.py | Done when: approval and rejection tests pass.
- [x] 6 (R26–R27): Add chat history and terminal commands. | Files: copilot/agent.py, copilot/cli.py | Done when: chat and new-session tests pass.
- [x] 7 (R28–R29): Handle tool errors and use configured model selection. | Files: copilot/agent.py | Done when: error recovery and settings tests pass.
- [x] 8 (L8): Add log summary and recent-event commands. | Files: copilot/cli.py | Done when: log command tests pass.
- [x] 9 (L4): Mask personal data and exclude API keys in every logged field; truncate message text. | Files: copilot/logs.py, tests/test_logs.py | Done when: all L4 acceptance tests pass.
- [x] Last: Run `uv run pytest`, review the feature and update the README and task status. | Done when: all required checks pass.
