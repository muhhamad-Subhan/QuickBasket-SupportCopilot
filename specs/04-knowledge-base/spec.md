# Spec: 04 Help center knowledge base

- Feature: 04 Help center knowledge base
- Status: Draft

> A spec says WHAT and WHY. Do not write code, file names or libraries here.

## 1. Goal
Help customers get answers from the supplied help pages, with a source they can recognize.

## 2. User stories
- As a customer, I want a relevant help answer so I can understand store policy.
- As a maintainer, I want to rebuild the index consistently when help pages change.

## 3. Rules
- P1: Add the Phase 2 packages for vector search, the web backend and its testing, and keep the Phase 1 packages. Add the optional package only if the lead agrees.
- P2: Add the new settings to the example settings and to the local settings.
- P3: Provide the configured embedding model and vector client, and a check command that prints one embedding's length and a Qdrant OK message.
- P4: Provide offline test fakes for embeddings and an in-memory vector store.
- P5: Ignore the database file and the local vector folder in version control.
- P6: Add at least three setup tests that pass with the network off.
- P7: Keep all Phase 1 tests passing.
- K1: Use the supplied help pages as the only source of help answers.
- K2: Split pages at headings and split long sections into overlapping pieces of at most 800 characters, keeping each piece's page file, page title and heading.
- K3: Use the same configured embedding model for pages and queries.
- K4: Store the chunks in the configured collection, using the configured cloud or local destination.
- K5: Rebuilding replaces the index and reports page and chunk counts without duplicates.
- K6: Return at most three results, best first, each with text, source and score.
- K7: Report not found when the best score is below the configured cutoff.
- K8: Report an unavailable help service clearly without stopping the caller.

## 4. Acceptance criteria
- P1-a: Given the Phase 2 packages are added, when the project is installed, then the Phase 1 and Phase 2 imports both work.
- P2-a: Given the new settings, when the example settings are inspected by name, then every new setting is listed without a secret value.
- P3-a: Given valid settings, when the check command runs, then it prints one embedding's length and "Qdrant OK".
- P4-a: Given the offline fakes, when they are used, then embeddings are deterministic and the vector store keeps data in memory only.
- P5-a: Given a database file and a local vector folder exist, when version control status is checked, then both are ignored.
- P6-a: Given the network is off, when the setup tests run, then at least three pass.
- P7-a: Given the Phase 1 test suite, when it runs after the setup change, then it still passes.
- K1-a: Given the 20 supplied help pages, when the pages are loaded, then each page is available with its title.
- K2-a: Given a help section longer than 800 characters, when it is split, then each piece is at most 800 characters and keeps its page file, page title and heading.
- K3-a: Given a delivery help section and a delivery question, when both are converted for search, then both use the configured embedding model.
- K4-a: Given a local destination is configured, when the index is built, then the collection contains the chunks in that destination.
- K5-a: Given the same 20 pages, when the index is rebuilt twice, then both runs report the same counts.
- K6-a: Given a question about delivery fees, when help search runs, then the results include text, source and score in best-first order.
- K7-a: Given a best score of 0.59 and cutoff 0.60, when search completes, then found is false and the results are empty.
- K8-a: Given the help store is unavailable, when a search is requested, then the result reports an error and no matches.
- K7-b: Given a cutoff of 0.60, when the best score is 0.60 or 0.61, then the result is accepted.
- K4-b: Given a cloud destination is configured, when the index is built, then the chunks are stored in the configured collection there.
- K2-b: Given a section of exactly 800 characters, when it is split, then it does not need a size split.
- K6-b: Given four matching chunks, when search returns results, then only the three highest scoring chunks are returned.

## 5. Edge cases
- At a score of 0.60 with a cutoff of 0.60, accept the result; at 0.61 accept it too.
- A section of exactly 800 characters needs no size split.
- An empty collection returns no matches.

## 6. Not included
- Editing the supplied help content.
- Optional keyword search.

## 7. Questions and client answers
| Question | Client's answer |
|---|---|
| Where do help answers come from? | The supplied help center pages. |
| Can a rebuild create duplicates? | No. Counts must remain stable. |

## 8. Change log
- v1: Draft based on the Phase 2 client brief and technical requirements.
- v2: Added the setup rules P1 to P7 and tightened K1, K2 and K6 against the Phase 2 technical requirements.
