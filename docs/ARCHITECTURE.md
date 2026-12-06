# DocuCheck Architecture

This document describes the current repository as verified during the documentation pass. Future roadmap capabilities are marked as planned rather than presented as implemented.

## Current data flow

```text
manuscript
  -> ingestion/parser and chunking
  -> claim extraction
  -> academic providers and cached papers
  -> passage retrieval / hybrid retrieval
  -> research graph planning and execution
  -> evidence verification and claim state
  -> citation eligibility/proposals and reports
```

## Implemented components

- **Ingestion:** PDF, DOCX, Markdown, and text parsing, chunking, and claim extraction under `src/ingestion/`.
- **Literature:** Semantic Scholar and OpenAlex adapters, normalized paper records, and cached retrieval under `src/literature/`.
- **Retrieval:** Passage evidence and hybrid retrieval under `src/retrieval/`; dense retrieval is optional and lexical fallback remains available. Dense retrieval is controlled by `DOCUCHECK_ENABLE_DENSE_RETRIEVAL`.
- **Research graph:** Planner, executor, verifier, claim extraction, and fact-check-only paths under `src/tree/`. State carries claims, evidence, verdicts, traces, statuses, and checkpoints where supported.
- **Citations:** URL/quote resolution and fail-closed citation proposal generation under `src/citations/`. APA formatting is supported for the current structured output path.
- **Sandbox:** E2B integration is available; local subprocess execution is disabled unless `DOCUCHECK_ALLOW_LOCAL_SANDBOX=1`.
- **Reporting:** Per-run output isolation and Markdown/JSON reporting under `src/writer/`.
- **Evaluation:** JSONL evaluation tooling under `evals/`, with explicit gold-context mode so oracle-assisted verification is not confused with independent retrieval.

## Important design decisions

- Evidence is represented at passage level wherever accessible, with source metadata and provenance retained.
- Retrieval and verification are separate concerns; gold evidence is not the normal independent-evaluation input.
- Uncertainty is a valid result. The system may abstain instead of manufacturing a verdict.
- Citation recommendations must fail closed when source identity or quoted evidence cannot be verified.
- Outputs are isolated per run so concurrent or repeated executions do not overwrite one another.
- Security-sensitive local execution is opt-in rather than the default.

## Current boundaries and risks

- There is no production API, authentication, queue, tenant database, or multi-user service layer.
- Checkpoint support exists where implemented, but a complete resume/loader workflow is not yet a production contract.
- Full-text availability and quote verification depend on provider access, licensing, and source URL behavior.
- Optional dense retrieval can incur model-download and first-run cost; its value must be measured against lexical retrieval.
- Stable document blocks, versioned anchors, a researcher workspace, approved manuscript insertion, and correction/re-verification are roadmap work.

## Extension rule

New components must fit the existing module boundaries and preserve the feature contract in `docs/FEATURE_PRESERVATION.md`. Prefer a measured improvement in an existing path over a new agent, service, dependency, or abstraction.
