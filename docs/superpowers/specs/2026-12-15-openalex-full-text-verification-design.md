# OpenAlex Full-Text Verification Design

**Status:** Approved direction; implementation not started

## Intent

Improve DocuCheck's Phase 1 research reliability by replacing the current
abstract-only independent smoke path with a bounded OpenAlex-first full-text
path where public source text is available. The system must distinguish source
identity, exact quote presence, and semantic entailment instead of treating
one successful check as proof of the others.

This directly addresses the current smoke result: 13.33% accuracy, 11.43%
macro-F1, and 80% abstention on 15 claims. The result shows that provider
discovery plus abstracts is not enough for defensible verification.

## Goals

- Discover OpenAlex works as today, preserving normalized paper records.
- Resolve only public, permitted full-text locations.
- Retrieve and parse accessible PDF text using existing ingestion dependencies.
- Preserve source ID, URL, format, availability, and passage location.
- Keep abstract-only evidence explicitly distinguishable from full-text evidence.
- Represent source verification, quote verification, and entailment separately.
- Abstain when full text is unavailable, a quote cannot be matched, or entailment
  is not established.
- Measure candidate retrieval, passage evidence, quote verification, and final
  verdicts separately.

## Non-goals

- Bypassing paywalls, robots rules, or access controls.
- Scraping arbitrary publisher pages.
- Adding a frontend, API, queue, database, or new provider.
- Treating a verified quote as automatic semantic support.
- Replacing the research graph or current citation proposal workflow.
- Claiming that OpenAlex provides exhaustive literature coverage.

## Constraints

- Use the existing Python architecture and `requests`/PyMuPDF dependencies.
- Preserve the `SUPPORTED`, `REFUTED`, and `UNVERIFIABLE` verdict contract.
- Preserve existing `Paper` construction and serialized output compatibility by
  using defaults for any new metadata.
- Keep the existing combined Semantic Scholar/OpenAlex path available.
- Do not expose gold evidence to independent retrieval or verification.
- Treat external URLs and downloaded content as untrusted input.
- Do not modify or push the local-only `docs/PRODUCT_REQUIREMENTS.md` file.

## Approaches considered

### A. Tune the current abstract heuristic

This is the smallest code change, but it optimizes verdict behavior without
fixing the missing evidence. It does not satisfy the PRD's full-text or
source/quote/entailment separation requirements.

### B. Add a bounded OpenAlex full-text slice — selected

Extend OpenAlex metadata with public full-text candidates, fetch only supported
formats, reuse the existing parser/chunker, and pass those passages to the
current verifier. Add explicit verification fields and metrics. This is the
smallest path that improves evidence quality while preserving the architecture.

### C. Build a general multi-provider full-text service

This would improve future coverage but introduces provider policy, caching,
format, concurrency, and operational complexity before the first path is
measured. It is deferred until the OpenAlex slice demonstrates value.

## Proposed behavior

```text
claim
  -> OpenAlex candidate works
  -> public full-text candidate (if available)
  -> bounded download and parser
  -> passage-level evidence with availability metadata
  -> source check
  -> quote check
  -> entailment check
  -> supported / refuted / unverifiable
```

Availability must be explicit: `full_text`, `abstract_only`, `metadata_only`,
`access_restricted`, `unsupported_format`, `source_unavailable`, or
`extraction_failed`.

Source verification answers whether the retrieved source corresponds to the
paper. Quote verification answers whether the passage occurs in retrieved
source text. Entailment answers whether that passage supports, contradicts, or
fails to establish the claim. None of these statuses may silently substitute
for another.

## Acceptance criteria

- OpenAlex independent evaluation can use public full text when available and
  falls back to clearly marked abstract-only context.
- Full-text passages retain paper ID, URL, format, and page/character location
  where the parser can provide it.
- A verified quote does not automatically set entailment to verified.
- Inaccessible or malformed sources produce an explicit non-fatal status.
- Citation proposals remain fail-closed and review-gated.
- Candidate retrieval metrics do not depend only on verifier-selected evidence.
- Tests cover successful PDF retrieval, unavailable source, unsupported format,
  malformed content, quote mismatch, and non-entailing quoted text.
- The smoke evaluation records the new statuses and is reproducible without
  gold evidence.

## Strategic alignment

This is the highest-priority roadmap task because it improves research evidence
quality, manuscript-audit reliability, researcher trust, and measurable
evaluation quality. It does not add unrelated product surface area or advance
the UI before the research engine is dependable.
