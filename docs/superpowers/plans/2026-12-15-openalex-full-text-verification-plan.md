# OpenAlex Full-Text Verification Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a bounded OpenAlex-first public full-text evidence path with separate source, quote, and entailment verification while preserving the current research engine.

**Architecture:** Extend the existing OpenAlex paper metadata with optional public full-text information. Add one small full-text retrieval/parsing boundary that reuses the existing document parser and emits `TextChunk` passages plus explicit availability status. Keep verification in the existing fact-checker, but store source, quote, and entailment outcomes independently and keep citation proposals fail-closed.

**Tech Stack:** Python, dataclasses, `requests`, existing PyMuPDF parser, existing `TextChunk`, pytest, current JSONL evaluation harness.

**Spec:** `docs/superpowers/specs/2026-12-15-openalex-full-text-verification-design.md`

## Global Constraints

- Preserve `SUPPORTED`, `REFUTED`, and `UNVERIFIABLE` verdicts.
- Do not expose gold evidence to independent retrieval or verification.
- Do not bypass paywalls, robots rules, or access controls.
- Use existing dependencies before adding any dependency.
- Preserve existing `Paper` constructors and serialized output compatibility with defaults.
- Keep `--retrieval-source combined` working.
- Do not modify or push local-only `docs/PRODUCT_REQUIREMENTS.md`.
- Update tests and persistent documentation only after behavior is verified.

## Review Focus

- OpenAlex returns a work with no public full-text location: report `abstract_only` or `metadata_only`, never treat it as a failed claim.
- A public URL returns HTML or malformed bytes instead of a supported PDF: report an explicit unsupported/extraction status without crashing the run.
- A quote exists in the source but does not entail the claim: keep quote verification true and entailment false/unknown.
- A source resolves but the retrieved content is not the expected paper: keep source verification failed and block citation eligibility.
- Full-text passage IDs and locations must remain tied to the OpenAlex paper ID and must not replace existing abstract passage IDs.

---

### Task 1: Extend OpenAlex metadata without breaking paper records

**Files:**
- Modify: `src/literature/fetcher.py`
- Test: `tests/test_literature.py` or the existing literature test module discovered before editing

**Interfaces:**
- `Paper` gains optional `full_text_url: str = ""` and `full_text_status: str = "metadata_only"` fields after existing fields so existing positional and keyword construction remains valid.
- `OpenAlexFetcher.search(query, limit)` populates the best public full-text candidate when OpenAlex exposes one and otherwise leaves the defaults.

- [ ] **Step 1: Write the failing tests**

Add mocked OpenAlex response tests asserting that a public PDF candidate is
normalized into `full_text_url`, while a work with no public location remains
`metadata_only` and still returns a valid `Paper`.

- [ ] **Step 2: Run the focused tests to verify they fail**

Run: `python -m pytest -q tests/test_literature.py -k "openalex"`

Expected: FAIL because the new metadata fields and mapping do not exist.

- [ ] **Step 3: Implement the minimal metadata mapping**

Request only the OpenAlex fields needed to identify a public location. Prefer
an openly accessible PDF URL; do not infer access from a DOI alone. Keep the
existing `url` field as the canonical source URL and use the new fields only
for full-text retrieval.

- [ ] **Step 4: Run the focused tests to verify they pass**

Run: `python -m pytest -q tests/test_literature.py -k "openalex"`

Expected: PASS.

- [ ] **Step 5: Commit the task**

Use a focused commit such as `feat: record public full-text candidates`.

### Task 2: Add bounded public full-text retrieval and parsing

**Files:**
- Create: `src/literature/fulltext.py`
- Modify: `src/ingestion/parser.py` only if a small in-memory parse helper is required
- Test: `tests/test_fulltext.py`

**Interfaces:**
- Create `FullTextResult` with `status`, `source_url`, `content_type`, `passages`, and `reason`.
- Create `FullTextFetcher.fetch(paper: Paper) -> FullTextResult`.
- Supported first-slice input is a bounded public PDF. Unsupported formats and
  missing locations return explicit statuses without raising to callers.

- [ ] **Step 1: Write failing tests**

Cover a successful mocked PDF response, missing URL, non-PDF content, malformed
PDF bytes, timeout/HTTP failure, and a valid PDF whose passages retain the
paper ID and page locations.

- [ ] **Step 2: Run the focused tests to verify they fail**

Run: `python -m pytest -q tests/test_fulltext.py`

Expected: FAIL because `FullTextFetcher` does not exist.

- [ ] **Step 3: Implement the fetcher**

Use the existing HTTP conventions and PyMuPDF parser. Enforce a bounded
response size, a timeout, supported content checks, and non-fatal status
mapping. Never write downloaded source content into the repository.

- [ ] **Step 4: Run the focused tests to verify they pass**

Run: `python -m pytest -q tests/test_fulltext.py`

Expected: PASS.

- [ ] **Step 5: Commit the task**

Use a focused commit such as `feat: retrieve public paper full text`.

### Task 3: Separate source, quote, and entailment outcomes

**Files:**
- Modify: `src/citations/resolver.py`
- Modify: `src/tree/state.py`
- Modify: `src/tree/nodes.py`
- Test: `tests/test_citations.py`
- Test: `tests/test_phase3_review.py`

**Interfaces:**
- Preserve existing URL `status` and `quote_verified` fields for compatibility.
- Add explicit quote outcome fields where needed, with `not_checked`, `verified`,
  `unverified`, or `not_available` states.
- Passage evidence must retain separate source, quote, and entailment metadata.

- [ ] **Step 1: Write failing regression tests**

Assert that a source can be URL-resolved while quote verification fails; a
quote can match while entailment remains unverified; and only independently
verified source plus quote plus entailment can make a citation proposal
`VERIFIED`.

- [ ] **Step 2: Run the focused tests to verify they fail**

Run: `python -m pytest -q tests/test_citations.py tests/test_phase3_review.py -k "quote or entailment or verified"`

Expected: FAIL because the current resolver path promotes quote verification
too directly into entailment state.

- [ ] **Step 3: Implement the smallest state transition change**

Keep the current conservative abstention behavior. Change only the metadata
and transition logic necessary to prevent quote verification from implying
semantic entailment. Preserve existing fail-closed citation proposal behavior.

- [ ] **Step 4: Run focused and full tests**

Run: `python -m pytest -q tests/test_citations.py tests/test_phase3_review.py`

Expected: PASS, followed by the full suite in Task 5.

- [ ] **Step 5: Commit the task**

Use a focused commit such as `fix: separate quote and entailment verification`.

### Task 4: Feed full-text passages into independent evaluation

**Files:**
- Modify: `evals/run_eval.py`
- Modify: `evals/schema.py`
- Modify: `evals/metrics.py`
- Test: `tests/test_evals.py`
- Modify: `evals/README.md`

**Interfaces:**
- Independent OpenAlex evaluation keeps candidate paper records separate from
  selected evidence records.
- Abstract fallback is tagged `abstract_only`; full-text chunks are tagged
  `full_text`.
- Metrics retain existing fields and add availability/full-text coverage and
  quote/entailment fields only with backward-compatible defaults.

- [ ] **Step 1: Write failing evaluation tests**

Assert that the independent runner prefers a successful full-text result,
falls back to abstract context with an explicit status, never uses gold
passages, and records candidate IDs separately from selected evidence IDs.

- [ ] **Step 2: Run focused tests to verify they fail**

Run: `python -m pytest -q tests/test_evals.py -k "independent or full_text or candidate"`

Expected: FAIL because the runner currently turns only paper abstracts into
passages and does not record full-text availability.

- [ ] **Step 3: Implement the minimal runner integration**

Inject the full-text fetcher so tests remain deterministic. Keep the combined
provider option unchanged. Do not make full-text retrieval a requirement for
all existing evaluation modes.

- [ ] **Step 4: Run focused tests to verify they pass**

Run: `python -m pytest -q tests/test_evals.py -k "independent or full_text or candidate"`

Expected: PASS.

- [ ] **Step 5: Update evaluation documentation**

Document the new statuses, the public-PDF limitation, and the rule that
abstract-only results cannot be interpreted as full-text verification.

- [ ] **Step 6: Commit the task**

Use a focused commit such as `feat: evaluate public full-text evidence`.

### Task 5: Verify the complete slice and record the result

**Files:**
- Modify: `docs/ROADMAP.md`
- Modify: `docs/ARCHITECTURE.md`
- Modify: `docs/ENGINEERING_LOG.md`
- Modify: `evals/results/CHANGELOG.md` only through the existing eval runner

- [ ] **Step 1: Run the full regression suite**

Run: `python -m pytest -q`

Expected: all existing tests pass with the new regression tests included.

- [ ] **Step 2: Run the bounded public smoke evaluation**

Run with dense retrieval disabled:

```powershell
$env:DOCUCHECK_ENABLE_DENSE_RETRIEVAL="0"
python -m evals.run_eval --dataset evals/data/smoke.jsonl --provider heuristic --context-mode independent --retrieval-source openalex --resolve-citations --notes "OpenAlex public full-text verification slice"
```

Record accuracy, macro-F1, abstention, candidate recall, full-text coverage,
URL resolution, quote verification, and entailment verification. Do not call
the result a production benchmark.

- [ ] **Step 3: Update persistent documentation**

Record the actual test and smoke outputs, remaining source-access limitations,
and whether the phase gate is met. Do not mark Phase 1 complete unless every
design acceptance criterion is actually evidenced.

- [ ] **Step 4: Review the diff and working tree**

Run: `git diff --check; git status --short`

Confirm that local-only `docs/PRODUCT_REQUIREMENTS.md` is not staged.

- [ ] **Step 5: Commit only the implementation slice**

Use a final focused commit such as `feat: add full-text evidence verification slice`.

Do not push automatically; remote publication requires separate explicit
authorization.
