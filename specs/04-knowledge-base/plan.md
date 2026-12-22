# Plan: 04 Help center knowledge base

- Spec: specs/04-knowledge-base/spec.md

> The plan describes how to meet the spec.

## 1. Approach
Help customers get answers from the supplied help pages, with a source they can recognize. Follow the Phase 2 technical contracts and keep the Phase 1 staff copilot working. Use supplied fictional data and offline fakes for automated checks.

## 2. Files
| File | New or changed | What it does |
|---|---|---|
| `copilot/config.py` | `Changed` | `Add the embedding model and vector client factories and the RAG check.` |
| `tests/fakes.py` | `Changed` | `Add deterministic fake embeddings and an in-memory vector client.` |
| `tests/test_setup.py` | `Changed` | `Cover the Phase 2 setup with the network off.` |
| `.env.example`, `.gitignore` | `Changed` | `List the new settings by name and ignore runtime storage.` |
| `copilot/knowledge.py` | `New` | `Load, split, index and search help pages.` |
| `copilot/cli.py` | `Changed` | `Expose rebuild-index.` |
| `tests/test_knowledge.py` | `New` | `Check K1–K8 with fake embeddings and in-memory storage.` |

## 3. Data
A chunk includes text, file, title, heading and source. Example source: Delivery times and fees › Delivery fee. Search results also include a score.

## 4. Functions
| Function | Input | Output | Rules |
|---|---|---|---|
| `get_embeddings(), get_vector_client()` | `Settings` | `Embedding model and vector client` | `P3` |
| `load_help_pages(folder="data/help")` | `Folder` | `Documents with file and title` | `K1` |
| `split_pages(pages, max_chars=800)` | `Documents` | `Chunks with file, title, heading and source` | `K2` |
| `build_index(client, embeddings, collection, folder)` | `Client and pages` | `Page and chunk counts` | `K3–K5` |
| `HelpSearch(client, embeddings, collection, min_score).search(query)` | `Question` | `found, results, error` | `K6–K8` |

## 5. Screens
The rebuild command prints page and chunk counts. Search results expose source and score for review.

## 6. Test plan
| Test name | Checks criterion | Test file |
|---|---|---|
| test_P3_rag_check | P3-a | tests/test_setup.py |
| test_P4_offline_fakes | P4-a | tests/test_setup.py |
| test_P5_ignored_storage | P5-a | tests/test_setup.py |
| test_K1_acceptance | K1-a | tests/test_knowledge.py |
| test_K2_acceptance | K2-a | tests/test_knowledge.py |
| test_K3_acceptance | K3-a | tests/test_knowledge.py |
| test_K4_acceptance | K4-a | tests/test_knowledge.py |
| test_K5_acceptance | K5-a | tests/test_knowledge.py |
| test_K6_acceptance | K6-a | tests/test_knowledge.py |
| test_K7_acceptance | K7-a | tests/test_knowledge.py |
| test_K8_acceptance | K8-a | tests/test_knowledge.py |
| test_K7b_boundary | K7-b | Relevant test file above |
| test_K2b_exact_size | K2-b | tests/test_knowledge.py |
| test_K4b_cloud_destination | K4-b | tests/test_knowledge.py |
| test_K6b_top_three | K6-b | tests/test_knowledge.py |

## 7. Risks
- The live Lahore example returned a match at 0.60. The cutoff is now 0.70, based on the three manual examples confirmed by the user. Evaluate the full help cases before relying on it for general search quality.
- Local rebuilds now clear points before deleting the collection. The disk regression test checks that old passages do not return after reopening.
- Check the acceptance criteria against the supplied brief before implementation.
- Use temporary storage and fakes for automated tests; keep Phase 1 tests passing.
- Keep the optional embedding package out unless the lead approves it.
- Put only setting names, never real keys, in the example settings.
- Record manual evidence only after running the relevant checks.
