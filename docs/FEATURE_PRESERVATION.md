# Feature Preservation Checklist

This is the regression contract for existing DocuCheck behavior. Before changing a capability, inspect its callers, models, output formats, fixtures, and tests. Preserve behavior unless a demonstrable defect requires a justified change.

| Capability | Current implementation area | Must preserve | Verification |
|---|---|---|---|
| PDF, DOCX, Markdown, TXT ingestion | `src/ingestion/` | Accepted formats, safe parsing, useful document text | Ingestion tests and malformed-input tests |
| Research claim extraction | `src/ingestion/claim_extractor.py` | Claim records, deterministic fallback behavior, reviewability | Claim extraction tests and eval fixtures |
| Academic provider integrations | `src/literature/` | Semantic Scholar/OpenAlex lookup and normalized paper metadata | Provider tests and mocked failure cases |
| Paper retrieval and caching | `src/literature/`, `cache/` | Reusable results, validation, safe failure behavior | Cache and retrieval tests |
| Passage-level evidence | `src/retrieval/`, `src/tree/` | Exact passages, source identity, locations, direction | Evidence model and graph tests |
| Support and contradiction verdicts | `src/tree/`, verification modules | `SUPPORTED`, `REFUTED`, `UNVERIFIABLE`, plus uncertainty | Verdict and abstention tests |
| Confidence and review flags | verification/state models | Low-confidence and insufficient-evidence findings remain visible | State/report tests |
| Citation eligibility and proposals | `src/citations/` | Fail-closed eligibility and provenance-backed proposals | Citation tests, including quote mismatch cases |
| Structured traces and run status | `src/tree/`, state models | Explainability, status transitions, reproducible metadata | Trace/state tests |
| Checkpoint behavior | state/checkpoint code | Safe writes and recoverable state where supported | Checkpoint tests |
| Sandbox execution | `src/sandbox/` | Local execution stays disabled by default; unsafe input is rejected | Sandbox security tests |
| Markdown and JSON reporting | `src/writer/`, pipeline output | Stable, inspectable output and per-run isolation | Writer and pipeline tests |
| Evaluation harness | `evals/` | Separate retrieval, verification, and end-to-end claims; explicit gold mode | Eval CLI/tests and documented metrics |

## Change checklist

- Read the relevant implementation and every caller before editing.
- Identify user-visible outputs, serialized fields, and compatibility constraints.
- Add a regression test for every bug fixed or behavior changed.
- Run focused tests, then the full suite when practical.
- Update architecture, roadmap, and engineering log when behavior changes.
- Do not remove a feature because a replacement seems cleaner without evidence and a migration plan.
- Do not call a roadmap item complete merely because a document describes it.
