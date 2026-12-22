# Tasks: 07 Customer web chat

- Plan: specs/07-web-chat/plan.md

> Tick a task only when its completion check passes. Write automated tests before code.

- [ ] 1 (W1–W8): Prepare the manual browser checklist. | Files: specs/07-web-chat/tasks.md | Done when: Every screen behavior has a check.
- [ ] 2 (W1): Build the login screen. | Files: web/ | Done when: Valid and failed login views work.
- [ ] 3 (W2–W4): Build chat and source display. | Files: web/ | Done when: Pending and completed replies display correctly.
- [ ] 4 (W5–W7): Add ticket view and conversation controls. | Files: web/ | Done when: Ticket replies, handover, new chat and logout work.
- [ ] 5 (W8): Adjust the layout for narrow screens and confirm the page holds no secrets. | Files: web/ | Done when: Manual phone-width and no-secret checks pass.
- [ ] 6 (W1, W2, W3, W4, W5, W6, W7, W8): Perform the feature's manual checks from Part 5 of the assignment. | Files: specs/07-web-chat/tasks.md | Done when: each observed result matches the brief.
- [ ] Last: Review the spec, plan and tasks against the implementation and run `uv run pytest`. | Done when: Phase 1 and new tests pass and the documentation matches the work.

## Browser checklist
- [ ] Log in with the supplied C-101 example.
- [ ] Try a wrong customer ID and wrong digits and confirm the same clear failure message appears.
- [ ] Ask a help question and confirm the source is visible below the answer.
- [ ] Select Talk to a person and confirm the ticket number, status and asked_for_human reason appear.
- [ ] Reply from the staff desk and confirm the reply, number, status and summary appear in My tickets.
- [ ] Check typing, Send, New chat and Log out.
- [ ] Force a failed chat request and confirm a readable error appears and Send works again.
- [ ] Confirm a reply without sources or a ticket shows no empty sections.
- [ ] Inspect the page and confirm it contains no API key or secret and calls only the backend.
- [ ] Repeat the layout check at phone width.
- [ ] Capture the requested screenshot of a source and ticket for the answer sheet.
