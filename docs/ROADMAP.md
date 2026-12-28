# DocuCheck Roadmap

`AGENTS.md` is the permanent engineering directive. This file is the canonical phased roadmap. `docs/PLAN.md` remains a detailed historical implementation and evaluation record; it is not a substitute for current status.

## Phase 0 — Repository audit and baseline

Status: established and being maintained.

- Inventory the repository, existing functionality, architecture, tests, security concerns, and technical debt.
- Verify evaluation modes, especially whether gold evidence is supplied to verification.
- Maintain the persistent documentation set and feature-preservation checklist.
- Record actual test and evaluation results; never present oracle-assisted results as independent retrieval performance.

Current baseline recorded during this documentation pass: `78 passed, 4 deselected, 5 warnings` on the existing test suite. The working tree also contains prior uncommitted audit-fix changes; they are intentionally preserved and are not part of this documentation-only task.

## Phase 1 — Research engine reliability

Priority: next engineering focus.

Strengthen claim extraction, independent academic retrieval, hybrid ranking where measured useful, passage-level attribution, support/contradiction handling, condition-aware comparisons, abstention, citation eligibility, and structured errors.

Evaluate separately:

- Claim extraction quality.
- Retrieval quality using Recall@K, MRR, and nDCG where appropriate.
- Verification precision, recall, F1, confidently-wrong rate, abstention quality, and evidence-direction accuracy.
- End-to-end manuscript audit quality.

The independent retrieval evaluation path is now wired to OpenAlex by default,
with the existing combined Semantic Scholar/OpenAlex pipeline retained as an
explicit option. It is covered by a no-gold-leakage test. The citation resolver
now gates supported findings on source-backed quote verification when enabled,
and the eval output records quote-verification rate. The next high-value
reliability task is broader full-text retrieval and entailment evaluation on
reachable source text.

The approved OpenAlex full-text slice is implemented on the feature branch:
public PDF candidates are fetched with explicit availability states, passages
retain page/source metadata, and candidate recall is measured separately from
selected evidence. Candidate retrieval diagnostics now also match gold sources
across DOI, provider IDs, and normalized titles, with MRR and nDCG recorded
alongside recall. The 2026-12-15 15-claim smoke run improved accuracy from
`13.33%` to `20.00%` and macro-F1 from `11.43%` to `19.44%`, but full-text
coverage was `52.00%`, exact quote verification was `6.67%`, and abstention was
`93.33%`. This hardened rerun is measurable progress, not a Phase 1
completion claim.

The corrected 2026-12-18 independent smoke records candidate recall, MRR, and
nDCG of `0.0769` each. This makes the retrieval gap measurable rather than
claiming that incompatible provider IDs represent zero retrieval coverage.

An evaluation-only TF-IDF reranking experiment retrieved 20 candidates and
selected 5, raising candidate recall/MRR/nDCG to `0.1538`. It did not pass the
acceptance gate because the gain was below 10 percentage points and the
confidently-wrong rate increased to `6.67%` from `0%`. Production retrieval is
unchanged. Ranking-induced verification errors were diagnosed from the saved
runs: reranking surfaced a negation-heavy passage that the lexical direction
classifier labeled contradictory for a supported claim, and the fail-closed
gate only protected `SUPPORTED` verdicts. The factual-verification path now
fails closed on unverified `REFUTED` verdicts as well, covered by a regression
test. An opt-in shadow mode now preserves the baseline verdict on disagreement.
Its smoke run restored confidently-wrong to `0%` with a `6.67%` fallback rate,
but the extra verification cost means it remains evaluation-only until SciFact
validation and latency measurement are complete.

The committed authenticated OpenAlex smoke at `4e930c0` (gold evidence
excluded, heuristic verifier, dense retrieval and citation URL checks disabled)
produced accuracy `33.33%`, macro-F1 `0.3452`, abstention `80%`, and
confidently-wrong `0%`. Candidate recall/MRR/nDCG remained `0.0769` and
selected-evidence recall remained `0`, so retrieval and evidence selection are
still the next reliability bottleneck.

## Phase 2 — Document intelligence

Build structured document representation, stable block IDs, paragraph/section and table-aware parsing, versioning, content hashes, stable claim-to-document anchors, page/character metadata, and anchor recovery. DOCX is the primary editable format; PDF auditing remains supported without attempting complex PDF editing initially.

## Phase 3 — Manuscript auditing workspace

Provide upload, extracted-claim review, manuscript navigation, audit findings, supporting and contradicting evidence, explanations, citation-gap review, source metadata, and unresolved/resolved finding tracking. Prioritize clarity over visual complexity.

## Phase 4 — Citation completion

After the research and document foundations are reliable, add evidence-backed citation selection, approved citation insertion, style formatting, bibliography generation, duplicate-reference detection, citation-to-claim validation, and DOCX export. Author approval is required before modifying a manuscript.

## Phase 5 — Correction and re-verification

Add evidence-backed correction suggestions, before/after comparison, accept/reject/edit actions, re-verification, revision history, and export while preserving the author’s intended meaning.

## Explicit non-priorities

Do not add generic chat, unnecessary multi-agent orchestration, plagiarism checking, humanizing, generic essay writing, social/collaboration infrastructure, unnecessary microservices, dozens of LLM integrations, decorative dashboards, or feature-count additions without strong evidence of product or engineering value.

## Execution rules

Work in small, coherent, reviewable increments. Every feature needs a measurable reason, tests, documentation updates, and regression review. Do not jump to later phases because they are more visible, and do not claim completion from documentation alone.
