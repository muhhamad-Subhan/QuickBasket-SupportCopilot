# Tasks: 04 Help center knowledge base

- Plan: specs/04-knowledge-base/plan.md

> Tick a task only when its completion check passes. Write automated tests before code.

- [x] 1 (P1–P7): Write offline setup tests. | Files: tests/test_setup.py | Done when: The embedding length and Qdrant check, fake embeddings and in-memory client are covered with the network off.
- [x] 2 (P1–P3, P7): Add the Phase 2 packages, settings and RAG configuration check. | Files: pyproject.toml, .env.example, copilot/config.py | Done when: The check command prints the embedding length and Qdrant OK, and Phase 1 tests pass.
- [x] 3 (P4–P6): Add offline fakes and ignore runtime storage. | Files: tests/fakes.py, .gitignore | Done when: At least three setup tests pass with the network off.
- [x] 4 (K1–K8): Write offline acceptance tests. | Files: tests/test_knowledge.py | Done when: Tests cover each criterion and initially fail where behavior is absent.
- [x] 5 (K1–K2): Load pages and split sections. | Files: copilot/knowledge.py | Done when: Source labels and size boundaries pass.
- [x] 6 (K3–K5): Build the index and rebuild command. | Files: copilot/knowledge.py, copilot/cli.py | Done when: Repeated builds give identical counts.
- [x] 7 (K6–K8): Return ranked results and clear search failures. | Files: copilot/knowledge.py | Done when: Cutoff, ranking and unavailable-store tests pass.
- [x] 8 (P1–P7, K1–K8): Perform the feature's manual checks from Part 5 of the assignment. | Files: specs/04-knowledge-base/tasks.md | Done when: each observed result matches the brief.
- [x] Last: Review the spec, plan and tasks against the implementation and run `uv run pytest`. | Done when: Phase 1 and new tests pass and the documentation matches the work.

## Manual checks
- [x] Run the embeddings and Qdrant check and record the embedding length and Qdrant OK. Observed 768 and Qdrant OK.
- [x] Rebuild twice and record the page and chunk counts. Both corrected runs returned 20 pages and 53 chunks. The stored point count was 53.
- [x] Search “How much is delivery?” and record the source and score. Delivery times and fees ranked first at 0.7318.
- [x] Search “doodh kharab tha, wapas kar sakte hain?” and record the fresh refund source. Fresh food quality, Milk and yogurt ranked first at 0.7541.
- [x] Search “Do you have a shop in Lahore?” and record the not-found result.
  The original 0.60 cutoff matched Delivery areas at 0.6787. The configured cutoff is now 0.70. An offline regression test covers the observed scores, and the user confirmed the live examples worked with the new cutoff.

The full offline suite passed with 143 tests. A local rebuild regression test covers removal of old points after reopening the index.
