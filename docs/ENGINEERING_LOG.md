# Engineering Log

This log records actual repository work and verification. It is not a list of intended features.

## 2026-12-06 — Fresh evaluation on `daab580`

Ran the public GenData 2026 and SciFact dev datasets with the heuristic provider and the current default `context_mode=none`:

- GenData 2026: accuracy `42.00%`, macro-F1 `19.72%`, confidently-wrong `0.00%`, abstention `100.00%`, retrieval recall `0.00%`.
- SciFact dev: accuracy `37.33%`, macro-F1 `18.12%`, confidently-wrong `0.00%`, abstention `100.00%`, retrieval recall `0.00%`.

Methodology review found that historical baseline `c909d4b` used gold evidence as context by default, so its retrieval and verification numbers are not directly comparable to the current production-like no-context run. Explicit current gold-context runs with dense retrieval disabled produced GenData accuracy `42.00%` / macro-F1 `19.72%` and SciFact accuracy `39.33%` / macro-F1 `23.93%`; retrieval recall was `0.98` and `0.9753`, respectively. These are oracle-context comparison runs, not independent retrieval quality.

The immediate reliability gap is verification: the current heuristic abstains almost universally, despite high evidence recall when gold context is supplied. Do not interpret the historical retrieval scores as current end-to-end quality.

## 2026-12-09 — Independent retrieval evaluation path

Added `context_mode=independent` to `evals/run_eval.py`. It reuses the existing `LiteraturePipeline` with the claim text as the query, converts returned paper abstracts into passage chunks, and passes only that retrieved context to verification. Gold evidence remains available only to metric scoring; a regression test asserts that gold passages do not enter independent context.

The full local suite passes with `79 passed, 4 deselected, 5 warnings`. A live smoke evaluation was attempted, but this environment could not reach Semantic Scholar/OpenAlex and the provider retry path was stopped; no live independent-retrieval score is claimed.

## 2026-12-09 — Source-backed quote safety gate

The fact-checker now uses `CitationResolver.verify_quote()` as a safety gate when citation resolution is enabled. A verified source quote marks the evidence as quote- and entailment-verified; a missing, unreachable, or mismatched quote downgrades the claim to `UNVERIFIABLE`, adds `quote_unverified`, and keeps the citation proposal in `needs_review`. Added regression tests for both successful and failed verification paths.

## 2026-12-09 — OpenAlex-first independent evaluation slice

Independent evaluation now defaults to OpenAlex-only retrieval, while the
existing combined provider path remains available through
`--retrieval-source combined`. The harness records exact quote-verification
rate separately from URL resolution, so a reachable landing page cannot be
mistaken for verified evidence. Added tests for provider selection and the new
metric. This remains an abstract-based smoke path; full-text source retrieval
and claim-level entailment evaluation are still the next reliability gap.

The live 15-claim smoke run completed at `outputs/evals/20261209T125704Z`:
accuracy `13.33%`, macro-F1 `11.43%`, abstention `80.00%`, URL resolution
`55.56%`, and exact quote verification `55.56%`. It confirms the path is
measurable, but also confirms that abstract-only retrieval is not sufficient
for reliable claim verification.

## 2026-12-15 — OpenAlex public full-text verification slice

Implemented the approved Phase 1 slice on branch
`codex/openalex-full-text-verification`: OpenAlex now records public PDF
candidates; `FullTextFetcher` returns bounded page-aware passages and explicit
availability states; independent evaluation prefers full text and records
candidate recall separately from selected evidence; and source, quote, and
entailment outcomes remain distinct. The full suite passes with `90 passed, 4
deselected, 5 warnings`.

The hardened live 15-claim smoke run completed at
`outputs/evals/20261215T105155Z`:
accuracy `20.00%`, macro-F1 `19.44%`, confidently-wrong `0.00%`, abstention
`93.33%`, candidate recall `0.00%`, full-text coverage `52.00%`, URL resolution
`6.67%`, and exact quote verification `6.67%`. Accuracy and F1 improved over
the previous abstract-only smoke result, but low candidate recall and source
verification show that retrieval/ranking and public-source resolution remain
the next reliability gaps. This does not complete Phase 1.

## 2026-12-06 — Persistent documentation baseline

### Inspected

- The complete DocuCheck Master Product & Engineering Directive.
- Existing `README.md` and the historical/detail-oriented `docs/PLAN.md`.
- Current source layout, tests, evaluation tooling, and the working tree state.

### Established

- Root `AGENTS.md` is the permanent instruction source for future Codex sessions.
- Product vision, phased roadmap, current architecture, feature-preservation rules, and engineering history now have dedicated documents.
- Existing `docs/PLAN.md` remains in place as historical implementation/evaluation detail rather than being overwritten.

### Verification baseline

- Latest recorded test result before this documentation-only change: `78 passed, 4 deselected, 5 warnings`.
- No implementation code was changed by this documentation task.
- Existing uncommitted audit-fix work was preserved; it must not be described as committed or pushed until separately verified and authorized.

### Recent implementation context preserved in the working tree

The repository contains prior uncommitted work addressing citation quote/URL fail-closed behavior, sandbox defaults, parser limits, graph statuses and stopping, UUID output isolation, checkpoints, cache validation/atomic writes, hybrid retrieval, shared Gemini usage, APA formatting, dependency cleanup, and regression tests. This log records context only; it does not claim those changes are committed or complete.

### Open engineering risks

- No production API, authentication, queue, or tenant isolation.
- Full checkpoint resume semantics are incomplete.
- Source access, licensing, and quote verification vary by provider.
- Dense retrieval integration and model-download cost need measurement.
- Retrieval-blind evaluation and source-backed entailment verification remain reliability priorities.

## Session handoff template

For each future session record:

- Inspected:
- Implemented:
- Files changed:
- Tests executed and actual results:
- Problems discovered:
- Remaining work:
- Next recommended task:

Never write “complete” without the corresponding test or operational evidence.

## 2026-12-18 — Identity-aware candidate retrieval diagnostics

### Implemented

- Added canonical source identity matching for DOI, OpenAlex, arXiv, Semantic
  Scholar, URL, and normalized-title forms.
- Wired identity matches into independent evaluation predictions.
- Added candidate MRR and nDCG while preserving raw selected-evidence recall.
- Documented the distinction between retrieval coverage and verifier evidence
  selection.

### Verification

- Focused identity and evaluation tests: `14 passed, 5 warnings`.
- Full suite: `99 passed, 4 deselected, 5 warnings`.
- Fresh independent OpenAlex smoke: accuracy `20.00%`, macro-F1 `0.1944`,
  candidate recall `0.0769`, candidate MRR `0.0769`, candidate nDCG `0.0769`,
  full-text coverage `0.5333`, and abstention `0.9333`.
- The retrieval metrics are now interpretable, but the low values confirm that
  ranking and source coverage remain the next Phase 1 reliability work.

## 2026-12-18 — Evaluation-only candidate reranking experiment

### Implemented

- Added an opt-in deterministic TF-IDF-style paper ranker using title/abstract
  relevance, bounded citation count, and novelty signals.
- Expanded the evaluation candidate pool to 20 and selected the top 5 only when
  `--candidate-ranker tfidf` is enabled.
- Kept production retrieval behavior unchanged.

### Result

- Full suite: `101 passed, 4 deselected, 5 warnings`.
- Smoke candidate recall/MRR/nDCG improved from `0.0769` to `0.1538`.
- Accuracy remained `20.00%`, but macro-F1 fell to `0.1841` and confidently
  wrong increased from `0%` to `6.67%`.
- The experiment failed the agreed acceptance gate and must not be promoted to
  production without diagnosing the verification regression.

### Safety follow-up

- Added opt-in shadow mode: baseline20 and TF-IDF top-5 are compared per claim;
  baseline is retained on verdict disagreement.
- Shadow smoke result: accuracy `20.00%`, macro-F1 `0.1944`, confidently-wrong
  `0%`, disagreement/fallback `6.67%`, and candidate recall/MRR/nDCG `0.1538`.
- Production retrieval remains unchanged; the reranker is still experimental.

## 2026-12-18 — Shared-pool selective shadow verification

### Implemented

- Shadow evaluation now fetches one 20-paper provider pool per claim.
- Baseline and TF-IDF candidate selections reuse that pool.
- Baseline verification runs only when reranked output is unverifiable, lacks
  evidence, or has confidence below `0.6`.
- Added a regression test proving supplied candidate pools bypass provider
  refetching.

### Verification

- Full suite: `103 passed, 4 deselected, 5 warnings`.
- A fresh shadow quality evaluation is still required before comparing latency
  and fallback behavior against the previous shadow result.

### Fresh evaluation result

- Full suite: `104 passed, 4 deselected, 5 warnings`.
- Candidate recall/MRR/nDCG: `0.1538` each.
- Confidently-wrong: `0%`, but abstention reached `100%` and fallback reached
  `100%`.
- Verdict: the fail-closed gate is safe but too conservative for product use;
  it must become evidence-direction-aware before rollout.

## 2026-12-25 — Restore fail-closed supported-claim verification

### Implemented

- Supported claims now become `UNVERIFIABLE` when an evidence quote cannot be
  verified against its source.
- Supporting evidence with unverified entailment also fails closed.
- Regression tests now assert that these claims are not marked supported.
- Condition mismatch detection now covers universal claims with restricted
  evidence and avoids flagging claims whose own scope matches the evidence.

### Verification

- Full local suite: `107 passed, 4 deselected, 6 warnings`.
- Independent OpenAlex smoke evaluation was attempted from commit `bfac456`;
  the provider returned HTTP `429 Too Many Requests` before the first claim
  completed, so no independent metrics were produced or recorded.

## 2026-12-28 — Ranking-induced verification error diagnosis

### Diagnosis

- Compared the baseline identity-aware run (`21cfb3c`, `20261218T174354Z`)
  with the TF-IDF reranking experiment (`d97340e`, `20261218T181539Z`).
- TF-IDF reranking improved candidate recall/MRR/nDCG from `0.0769` to
  `0.1538`, but changed `smoke_003` (gold `SUPPORTED`) to `REFUTED` at
  confidence `0.75`. The newly selected candidate passage contained negation
  language that the lexical direction classifier treated as contradiction.
- The fail-closed citation gate only protected `SUPPORTED` verdicts. An
  unverified `REFUTED` verdict could therefore survive with high confidence,
  which also explains the `6.67%` confidently-wrong rate in that run.

### Implemented

- `fact_checker_node` now fails closed for both decisive verdict directions:
  an unverified `REFUTED` verdict based on contradicting evidence is downgraded
  to `UNVERIFIABLE` with lowered confidence and the existing quote review flag.
- The LLM verification path leaves passage-level `entailment_verified` unset
  because its response contains only a claim-level verdict, not evidence IDs.
- Added a regression test covering an unverified lexical contradiction.

### Verification

- Focused review/OpenAlex/eval tests: `39 passed, 5 warnings`.
- Full local suite: `112 passed, 4 deselected, 6 warnings`.
- Independent OpenAlex smoke at committed `4e930c0`, with gold evidence
  excluded, heuristic verification, and dense retrieval/citation URL checks
  disabled for a deterministic baseline: accuracy `33.33%`, macro-F1 `0.3452`,
  confidently-wrong `0%`, abstention `80%`, candidate recall/MRR/nDCG
  `0.0769`, and full-text coverage `41.33%`.

### Remaining

- Improve candidate retrieval and supporting-evidence selection; the committed
  smoke still has candidate recall `0.0769` and selected-evidence recall `0`.
- Continue Phase 1 with contradictory-evidence discovery (REQ-005) and
  reproducible benchmark snapshots.
