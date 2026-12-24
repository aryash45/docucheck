# SDD ledger — plan: docs/superpowers/plans/2026-12-15-openalex-full-text-verification-plan.md

Base branch: `main`
Working branch: `codex/openalex-full-text-verification`

Pre-flight: Tasks 1→4 share the `Paper` metadata, full-text result, and verification status interfaces. Task 1 must preserve `Paper` construction; Task 2 consumes its optional full-text URL; Task 3 consumes passage verification metadata; Task 4 consumes both full-text status and separated verification outcomes. No conflicting interface found.

Task 1: complete (commit b3f22b5, tests: `python -m pytest -q tests/test_openalex_metadata.py` → 2 passed)

Task 2: complete (commit 8631404, tests: `python -m pytest -q tests/test_fulltext.py` → 4 passed)

Task 3: complete (commit f49fe33, tests: `python -m pytest -q tests/test_citations.py tests/test_phase3_review.py` → 20 passed)

Task 4: complete (commit e97acde, tests: `python -m pytest -q tests/test_evals.py` → 10 passed)

Final review: fresh reviewer found 5 Critical/Important findings and 1 Minor. Fixed all six in commit 3eca4bd. Regression tests were written RED and now pass; full suite: `97 passed, 4 deselected, 5 warnings`.

Final: fixed wrong-paper source verification — PDF metadata mismatch now returns `source_mismatch` and source verification remains separate — cost if wrong was evidence attribution to the wrong paper.
Final: fixed PDF quote verification — resolver parses PDF bytes with PyMuPDF — cost if wrong was false quote failures and unnecessary abstention.
Final: fixed gold-mode compatibility — `full_text_statuses` is initialized before context branching — cost if wrong was breaking the historical oracle fixture.
Final: fixed URL/size boundary — private/local targets are blocked and streamed responses stop at the byte limit — cost if wrong was SSRF or memory denial-of-service exposure.
Final: fixed end-to-end PDF regression coverage — valid and mismatched quote paths are tested through the fact-checker — cost if wrong was shipping an unprotected critical path.
Final: fixed abstract fallback provenance — attempted full-text URL is retained in fallback metadata — cost if wrong was weaker debugging and source traceability.

Final verification: hardened public smoke `outputs/evals/20261215T105155Z` → accuracy `20.00%`, macro-F1 `19.44%`, abstention `93.33%`, candidate recall `0.00%`, full-text coverage `52.00%`, quote verification `6.67%`.

Task 5: complete (commits b3f22b5..d0799d5, tests: `python -m pytest -q` → 97 passed, 4 deselected, 5 warnings; smoke completed)
