# DocuCheck
## Product Requirements Document — Remaining Product Scope

**Version:** 1.0  
**Date:** 15 December 2026  
**Product:** DocuCheck  
**Positioning:** From research auditing to evidence-verified manuscripts.  
**Document status:** Proposed product and engineering requirements  
**Scope:** Remaining development only; existing functionality is explicitly excluded from redevelopment.

---

# 1. Executive Summary

DocuCheck is an evidence-intelligence platform designed to help researchers determine whether the claims in their manuscripts are actually supported by academic literature.

The fundamental problem is not finding papers related to a topic. It is determining whether a particular source contains evidence that supports a particular claim, whether that support is conditional, whether contradictory findings exist, and whether the manuscript accurately represents the available evidence.

DocuCheck already has the foundations of a research-auditing engine:

- Document ingestion and claim extraction.
- Academic literature discovery.
- Passage-level evidence retrieval.
- Initial evidence verification.
- Citation resolution and citation proposals.
- Structured reporting and evaluation infrastructure.

The remaining product must turn this foundation into a reliable manuscript-auditing workflow.

The long-term experience should allow a researcher to upload a manuscript, inspect its claims, understand the evidence behind each finding, resolve citation gaps, approve corrections, and export a revised manuscript without losing control of the original work.

The product must prioritize evidence quality, traceability, and researcher trust over the number of features.

## 1.1 Product objective

Build a system that can answer:

> For every important research claim in this manuscript, what does the independently discovered academic evidence actually establish, under which conditions, and how confidently can we verify it?

## 1.2 Product principles

1. Evidence must precede recommendations.
2. Semantic similarity must never be treated as proof of support.
3. Independent retrieval and verification must be evaluated separately.
4. Contradictory evidence must remain visible.
5. Uncertainty must be represented honestly.
6. Every finding must be traceable to its source.
7. Manuscript changes must require researcher approval.
8. Existing functionality must be preserved unless a verified defect requires modification.

---

# 2. Current Product Baseline

This section establishes what must not be unnecessarily rebuilt.

## 2.1 Existing functionality

| Component | Existing capability | PRD treatment |
|---|---|---|
| Document ingestion | PDF, DOCX, Markdown, TXT | Preserve and extend structurally |
| Claim extraction | Research claim extraction and claim IDs | Preserve; improve quality and evaluation |
| Academic discovery | Semantic Scholar and OpenAlex | Preserve; improve coverage |
| Paper metadata | Normalized academic paper records | Preserve and enrich |
| Literature caching | Local cache and FAISS infrastructure | Preserve and harden |
| Passage retrieval | Lexical and optional dense retrieval | Preserve; improve ranking |
| Research graph | Planner, executor, verifier, and fact-check-only path | Preserve; improve verification |
| Evidence representation | Source IDs, passages, locations, directions, scores | Preserve and extend where necessary |
| Claim verdicts | SUPPORTED, REFUTED, UNVERIFIABLE | Preserve and improve reliability |
| Citation resolution | URL and exact-quote checks | Correct and extend |
| Citation proposals | Fail-closed proposal generation | Preserve |
| Citation formatting | APA support | Preserve; extend later |
| Reporting | Markdown and JSON outputs | Preserve |
| Evaluation | JSONL harness and baseline metrics | Preserve; improve methodology |

## 2.2 Important existing limitations

These are not greenfield features. They are known reliability gaps.

- Independent retrieval currently has an abstract-based evaluation path.
- Full-text evidence retrieval is not sufficiently developed.
- Exact quote verification and semantic entailment are not reliably separated.
- Retrieval metrics need to measure retrieved candidates independently of final verifier-selected evidence.
- Document parsing does not yet provide the complete structured representation needed for durable manuscript editing.
- Stable document anchors and version-aware claim locations are not established.
- The researcher-facing review workspace does not exist.
- Approved manuscript editing and correction/re-verification are not implemented.

These limitations determine the development order.

---

# 3. Target Users

## 3.1 Primary user: Academic researcher

A researcher preparing a journal article, conference paper, thesis, or research manuscript.

**Needs:**
- Verify whether claims are supported by the cited literature.
- Find relevant evidence beyond the references already present.
- Discover contradictory findings.
- Identify overgeneralizations and missing conditions.
- Check citation relevance and accuracy.
- Review findings before submitting a manuscript.

## 3.2 Secondary user: Research student

A postgraduate or undergraduate student preparing a thesis, dissertation, or literature review.

**Needs:**
- Understand which claims need stronger evidence.
- Find academic sources relevant to individual claims.
- Avoid citing papers that only discuss a topic without supporting the statement.
- Identify unsupported conclusions before submission.

## 3.3 Secondary user: Research supervisor or reviewer

A supervisor reviewing the quality and evidence behind a manuscript.

**Needs:**
- Inspect potentially problematic claims quickly.
- Understand why a finding was flagged.
- Examine supporting and contradicting passages.
- Review unresolved issues across a document.

## 3.4 Initial target market

The first product should focus on researchers and research students working with evidence-heavy academic manuscripts.

It should not attempt to serve every type of writer or become a general-purpose writing assistant.

---

# 4. Product Scope

The remaining product is divided into six development phases.

| Phase | Name | Primary outcome |
|---|---|---|
| 1 | Research Engine Reliability | Trustworthy evidence retrieval and verification |
| 2 | Document Intelligence | Stable, structured, version-aware manuscript representation |
| 3 | Manuscript Auditing Workspace | Researcher-facing audit and review experience |
| 4 | Citation Completion | Evidence-backed citation selection and approved insertion |
| 5 | Correction and Re-verification | Safe, evidence-backed manuscript corrections |
| 6 | Productization | Reliable deployment, user management, and commercial readiness |

Phases must be completed in order unless a dependency is explicitly resolved.

---

# 5. Phase 1 — Research Engine Reliability

**Priority: Critical**

The research engine is the foundation of the entire product.

A visually polished application with unreliable evidence verification would damage the product more than it would help.

## 5.1 Objective

Improve the existing research pipeline so that it can retrieve relevant academic evidence independently, evaluate individual passages, distinguish support from contradiction, recognize conditions, and abstain when the available evidence is insufficient.

This phase improves existing capabilities rather than replacing the research graph.

## 5.2 Requirement REQ-001: Independent full-text evidence retrieval

**Problem**

The current independent evaluation path retrieves academic papers and uses abstracts as evidence context.

Abstracts are useful for discovering relevant work, but they often do not contain enough information to verify detailed claims.

For example, a claim about a model's performance under a particular experimental condition may require access to the methodology or results section.

**Requirements**

The existing literature pipeline must be extended to support a staged retrieval process:

1. Discover relevant papers through existing academic providers.
2. Normalize paper identifiers, DOI, metadata, and source URLs.
3. Resolve available full-text locations.
4. Determine whether the paper is accessible.
5. Retrieve available full-text content.
6. Extract structured passages from the document.
7. Associate each passage with its original paper and location.
8. Send relevant passages to the existing verification pipeline.

The system must distinguish:

- Abstract available.
- Full text available.
- Full text partially available.
- Metadata only.
- Access restricted.
- Source unavailable.
- Extraction failed.

**Important constraints**

- Do not bypass publisher paywalls.
- Do not assume every DOI provides full text.
- Respect provider terms, copyright, and access restrictions.
- Preserve source provenance.
- Do not treat an inaccessible paper as evidence against a claim.

**Acceptance criteria**

- Full-text availability is represented explicitly.
- Retrieved passages preserve source identity and document location.
- Abstract-only and full-text evidence remain distinguishable.
- Retrieval failures do not silently become negative verification results.
- Provider failures do not corrupt existing cached records.
- Tests cover inaccessible, partially available, malformed, and successfully retrieved sources.

## 5.3 Requirement REQ-002: Separate source verification, quote verification, and entailment

**Priority: Critical**

These are three different questions and must never be represented by the same status.

### A. Source verification

Does the source correspond to the claimed academic work?

Examples:
- DOI resolves to the expected paper.
- Bibliographic metadata matches.
- Source identity is sufficiently established.

### B. Quote verification

Does the quoted passage actually appear in the retrieved source?

Examples:
- Exact text match.
- Normalized text match.
- Location and passage provenance established.

### C. Semantic entailment

Does the passage actually support or contradict the manuscript claim?

Examples:
- The source explicitly supports the statement.
- The source contradicts the statement.
- The passage supports the claim only under particular conditions.
- The passage is relevant but does not establish the claim.

A verified quotation is not proof of semantic entailment.

**Requirements**

The existing verification pipeline must:

1. Preserve source identity status.
2. Preserve quote verification status.
3. Evaluate semantic entailment separately.
4. Attribute entailment decisions to individual passages.
5. Preserve the reasoning behind the attribution.
6. Avoid assigning entailment verification to every supporting passage merely because the overall claim received a SUPPORTED verdict.
7. Distinguish inaccessible text from a genuine quote mismatch.

**Acceptance criteria**

- Exact quote verification cannot automatically set semantic entailment to true.
- Each evidence passage has its own verification outcome.
- A quote that exists but does not support the claim is not considered supporting evidence.
- A valid source with inaccessible full text is not incorrectly labelled as a verified quotation.
- Citation eligibility requires the appropriate independent checks.
- Regression tests cover all three verification dimensions.

## 5.4 Requirement REQ-003: Passage-level evidence attribution

**Problem**

A claim-level verdict alone is insufficient.

A researcher needs to understand which specific passages support the conclusion.

**Requirements**

For every evaluated claim, the system must preserve:

- Claim identifier.
- Evidence passage identifier.
- Source identifier.
- Source title.
- Passage text.
- Source location.
- Evidence direction.
- Semantic entailment result.
- Confidence.
- Verification rationale.
- Relevant conditions.
- Retrieval provenance.

Evidence must be evaluated individually before it contributes to the overall claim verdict.

**Acceptance criteria**

- Every supporting or contradicting finding maps to an identifiable passage.
- A claim cannot become SUPPORTED merely because a relevant paper exists.
- Multiple passages from the same paper are not treated as independent publications.
- The overall verdict can be traced back to its constituent evidence.

## 5.5 Requirement REQ-004: Condition-aware verification

**Problem**

Research findings are frequently conditional.

A paper may demonstrate that an intervention works for one population, dataset, environment, or experimental setup without establishing that it works universally.

**Requirements**

The verifier must identify relevant conditions in both the claim and the evidence.

Condition categories should include:

| Category | Example |
|---|---|
| Population | Adults, children, specific patient groups |
| Dataset | Benchmark, sample, geographical dataset |
| Environment | Laboratory, production, controlled environment |
| Methodology | Experimental design, model architecture |
| Measurement | Accuracy, precision, recall, latency |
| Time period | Short-term, long-term |
| Magnitude | Effect size, threshold, percentage |
| Assumptions | Preconditions and model assumptions |

The system should detect:

- Claim generalizes beyond the evidence.
- Claim omits an important limitation.
- Claim changes the measured outcome.
- Claim misrepresents the experimental conditions.
- Claim is supported only under a narrower scope.

**Example**

Manuscript claim:

"Method A consistently outperforms Method B."

Retrieved evidence:

"Method A outperformed Method B on Dataset X under the evaluated configuration."

Expected finding:

The evidence supports a narrower statement, not the unrestricted generalization.

**Acceptance criteria**

- Relevant conditions are preserved in the evidence record.
- Condition mismatches are surfaced for review.
- The system does not silently generalize a narrow finding.
- Researchers can inspect the exact condition that caused a mismatch.

## 5.6 Requirement REQ-005: Contradictory evidence discovery

**Objective**

Find credible evidence that disagrees with a manuscript claim.

This must be part of the existing research pipeline, not a separate generic chatbot.

**Requirements**

The system should:

1. Retrieve literature relevant to the claim.
2. Evaluate supporting and contradicting passages.
3. Identify disagreements across sources.
4. Distinguish genuine contradiction from differences in methodology or conditions.
5. Preserve publication dates and source metadata.
6. Present the evidence supporting each side.

Possible outcomes:

- Supporting evidence found.
- Contradicting evidence found.
- Mixed evidence.
- Conditional disagreement.
- Insufficient evidence.
- No contradiction identified within the retrieved evidence.

The last outcome must not be presented as proof that no contradictory research exists.

**Acceptance criteria**

- Contradicting evidence remains visible even when the overall claim is supported.
- Contradiction findings include source passages.
- Differences in experimental conditions are not automatically classified as direct contradictions.
- The system does not claim exhaustive literature coverage.

## 5.7 Requirement REQ-006: Retrieval and verification evaluation

**Objective**

Establish a trustworthy measurement framework for the research engine.

The existing evaluation harness must be extended, not replaced.

### Retrieval evaluation

Measure:
- Recall@K.
- Mean Reciprocal Rank.
- nDCG.
- Candidate coverage.
- Source diversity.
- Full-text availability.

### Verification evaluation

Measure:
- Per-class precision.
- Per-class recall.
- Macro-F1.
- Evidence-direction accuracy.
- Entailment accuracy.
- Confidently-wrong rate.
- Abstention rate.
- Abstention quality.
- Calibration.

### End-to-end evaluation

Measure:
- Claim extraction quality.
- Correctly identified unsupported claims.
- Correctly identified contradictory claims.
- Citation relevance.
- Condition mismatch detection.
- Overall manuscript audit quality.

**Critical evaluation rule**

Retrieved candidate papers and final selected evidence must be recorded separately.

Retrieval recall must be measured against the retrieved candidate set, not only the evidence ultimately selected by the verifier.

Gold evidence must remain unavailable to the independent retrieval and verification path.

### Benchmark requirements

Create a curated benchmark containing:

- Supported claims.
- Refuted claims.
- Insufficient-evidence claims.
- Partially supported claims.
- Condition-mismatch claims.
- Claims with conflicting literature.
- Claims with unavailable source text.

Each benchmark example should have documented evidence and annotation rationale.

**Acceptance criteria**

- Oracle-assisted and independent results are reported separately.
- Retrieval and verification metrics are independently calculated.
- Evaluation runs are reproducible.
- Dataset versions and configurations are recorded.
- A change cannot be called an improvement solely because abstention decreased.
- No fabricated performance improvements are presented.

## 5.8 Phase 1 completion gate

Phase 1 is complete only when:

- Source, quote, and entailment verification are separate.
- Individual evidence passages receive independent attribution.
- Full-text availability is handled correctly.
- Condition mismatches are represented.
- Contradictory evidence is preserved.
- Retrieval metrics measure actual retrieval.
- A reproducible benchmark demonstrates measurable improvements.
- Existing tests and functionality remain intact.

Do not begin major workspace development before these requirements are sufficiently reliable.

---

# 6. Phase 2 — Document Intelligence

**Priority: High**

## 6.1 Objective

Transform the existing flat document representation into a structured, stable, version-aware manuscript model.

This is essential because future findings must remain connected to the correct paragraph, table, heading, and claim even after a researcher edits the manuscript.

## 6.2 Requirement DOC-001: Structured document representation

The existing parser must be extended to preserve document structure.

Required elements:

- Document identifier.
- Document version.
- Sections.
- Headings and heading levels.
- Paragraphs.
- Tables.
- Table rows and cells.
- Lists.
- Captions.
- References and bibliography sections.
- Page information where available.
- Original text and normalized text.
- Parser warnings.

PDF and DOCX must remain supported.

DOCX should be prioritized as the editable manuscript format.

PDF remains primarily an auditing and review format during the initial product release.

## 6.3 Requirement DOC-002: Stable document block identifiers

Every meaningful document block must receive a stable identifier.

Example:

- `section_001`
- `paragraph_014`
- `table_003`
- `table_003_row_002`

Identifiers must not rely exclusively on the paragraph's current position.

**Requirements**

- Each block has a persistent ID within its document version.
- Each block stores a content hash.
- Each block retains its original text.
- Claims reference the block from which they were extracted.
- Evidence findings retain their manuscript anchor.
- Repeated text must not produce ambiguous anchors.

## 6.4 Requirement DOC-003: Versioning and change detection

Researchers must be able to upload a revised manuscript without losing the history of previous audit results.

**Requirements**

- Every upload creates or updates a document version.
- Content hashes identify changed blocks.
- Unchanged blocks retain their identity where possible.
- Changed blocks receive updated versions.
- Deleted blocks are recorded.
- Claim-to-block associations are reconciled.
- Findings associated with modified claims become stale until re-verified.

**Acceptance criteria**

A minor change to one paragraph must not invalidate every unrelated finding in the document.

## 6.5 Requirement DOC-004: Anchor recovery

Document editing can change paragraph positions and text.

The system must attempt to reconnect existing findings to the correct manuscript location using:

- Stable block identifiers.
- Content hashes.
- Nearby text.
- Section context.
- Claim text similarity.

If recovery is ambiguous, the system must request manual review.

It must never silently attach an old finding to an unrelated paragraph.

## 6.6 Requirement DOC-005: Table-aware claim handling

Research claims can appear inside tables.

The parser must retain:
- Table identifier.
- Row and column positions.
- Cell content.
- Caption.
- Associated section.

Claims extracted from tables must remain linked to their original cells.

## 6.7 Phase 2 completion gate

- Structured DOCX representation works.
- PDF auditing remains functional.
- Claims have stable document anchors.
- Document versions can be compared.
- Changed claims can be identified.
- Stale findings can be detected.
- Anchor recovery is tested against realistic document edits.

---

# 7. Phase 3 — Manuscript Auditing Workspace

**Priority: High**

## 7.1 Objective

Build the first researcher-facing interface around the existing Python research engine.

The workspace should make the audit understandable and actionable without exposing internal implementation complexity.

## 7.2 Product experience

The primary workflow:

1. Researcher opens DocuCheck.
2. Uploads a manuscript.
3. Reviews document extraction.
4. Starts an audit.
5. Waits for the research pipeline to finish.
6. Opens the audit workspace.
7. Reviews findings.
8. Inspects evidence and sources.
9. Marks findings resolved or leaves them open.
10. Exports the audit report.

The interface must not require the user to understand retrieval pipelines, embeddings, model providers, or graph execution.

## 7.3 Requirement UI-001: Manuscript upload

**Requirements**

- Upload PDF and DOCX.
- Display filename and file size.
- Validate supported formats.
- Display parsing progress.
- Show parsing errors and warnings.
- Allow the user to confirm the extracted manuscript before starting an audit.
- Preserve the original uploaded file.

The workspace must not silently modify the uploaded manuscript.

## 7.4 Requirement UI-002: Audit overview

Provide a summary of the manuscript audit.

Required information:

- Document name.
- Document version.
- Audit creation date.
- Audit status.
- Number of extracted claims.
- Number of supported claims.
- Number of refuted claims.
- Number of unverifiable claims.
- Number of claims requiring review.
- Number of citation gaps.
- Number of unresolved findings.

Counts must reflect actual verification results.

The dashboard must not turn uncertain findings into a misleading document-quality score.

## 7.5 Requirement UI-003: Manuscript navigation

Provide a manuscript viewer with:

- Document sections.
- Heading navigation.
- Page navigation for PDF.
- Paragraph navigation.
- Claim highlighting.
- Finding indicators.
- Source anchors.

Selecting a claim must take the researcher to its original manuscript location.

The viewer must distinguish between:
- Claims extracted by DocuCheck.
- Findings generated by verification.
- Changes proposed by the researcher.

## 7.6 Requirement UI-004: Claim review panel

Every claim should have a dedicated review view.

Display:

1. Original manuscript claim.
2. Current verification status.
3. Confidence.
4. Evidence summary.
5. Supporting passages.
6. Contradicting passages.
7. Conditions and limitations.
8. Source metadata.
9. Review flags.
10. Researcher resolution status.

Possible review states:

- Not reviewed.
- Under review.
- Accepted.
- Rejected.
- Needs more evidence.
- Resolved.

Researcher review status must remain separate from the model's verification verdict.

## 7.7 Requirement UI-005: Evidence inspection

A researcher must be able to inspect the actual source evidence.

Each evidence card should show:

- Paper title.
- Authors.
- Publication year.
- DOI or source URL.
- Provider.
- Retrieved passage.
- Source location.
- Evidence direction.
- Verification status.
- Relevant conditions.
- Explanation of why it was selected.

Where possible, provide a link to the original source.

If full text is unavailable, clearly indicate the limitation.

## 7.8 Requirement UI-006: Finding filters

Allow researchers to filter findings by:

- Verification verdict.
- Evidence direction.
- Review status.
- Citation status.
- Confidence range.
- Condition mismatch.
- Source availability.
- Section.

Filtering must operate on existing audit records and must not initiate additional verification.

## 7.9 Requirement UI-007: Finding resolution

Researchers must be able to:

- Accept a finding.
- Reject a finding.
- Mark it for further investigation.
- Add a reviewer note.
- Mark it resolved.
- Reopen a previously resolved finding.

A researcher's decision must not overwrite the original model output.

The audit record must preserve both.

## 7.10 Requirement UI-008: Audit history

Store and display previous audit runs for a manuscript.

Required information:

- Audit ID.
- Document version.
- Timestamp.
- Configuration.
- Audit status.
- Number of findings.
- Completion or failure reason.

Researchers should be able to compare the results of two audit runs.

## 7.11 Non-functional workspace requirements

- Responsive desktop-first interface.
- Clear loading, error, and empty states.
- No blocking UI during long-running audits.
- Accessible text and contrast.
- Large manuscripts must not require loading the entire document into the browser at once.
- Findings must remain navigable even when a document contains many claims.

## 7.12 Phase 3 completion gate

A researcher must be able to complete an entire audit review using the interface without manually inspecting JSON files or running Python commands.

The interface must preserve all existing research-engine functionality.

---

# 8. Phase 4 — Citation Completion

**Priority: Medium-High**

## 8.1 Objective

Move from identifying citation gaps to recommending and inserting appropriate evidence-backed citations.

The existing citation proposal generator and APA formatting must be reused.

## 8.2 Requirement CIT-001: Citation gap identification

Identify manuscript claims that:

- Have no citation.
- Have citations that do not support the claim.
- Have incomplete bibliographic references.
- Have citations that support only part of the statement.
- Require additional evidence.
- Have conflicting evidence that warrants researcher attention.

A missing citation must not automatically imply that a claim is false.

## 8.3 Requirement CIT-002: Evidence-backed citation selection

Recommend citations only when:

- The source identity is established.
- The evidence passage is accessible and traceable.
- The passage has been evaluated for semantic support.
- Relevant conditions are preserved.
- The source is appropriate for the claim.

Each recommendation must explain why the source is relevant.

The system should prefer direct evidence over a paper that merely mentions the topic.

## 8.4 Requirement CIT-003: Citation styles

Extend existing APA formatting to support additional common styles.

Initial priority:

1. APA 7th edition.
2. IEEE.
3. MLA.
4. Chicago.

Formatting must be tested against representative references.

Citation style formatting must remain separate from evidence verification.

A correctly formatted citation is not necessarily a correct citation.

## 8.5 Requirement CIT-004: Duplicate reference detection

Detect references that appear to represent the same academic work.

Use:
- DOI.
- Normalized title.
- Author list.
- Publication year.
- Provider identifiers.

The researcher must be able to inspect and approve duplicate consolidation.

Do not merge records solely because their titles are similar.

## 8.6 Requirement CIT-005: Approval-gated citation insertion

The researcher must be able to:

- Review a proposed citation.
- Preview its formatted appearance.
- Approve or reject insertion.
- Choose an appropriate insertion location.
- Inspect the resulting bibliography entry.

No citation may be inserted automatically without approval.

## 8.7 Requirement CIT-006: DOCX export

Support exporting an updated DOCX manuscript.

Requirements:

- Preserve document structure where possible.
- Preserve headings and tables.
- Preserve existing references.
- Insert only approved citations.
- Avoid overwriting the original file.
- Generate a separate output version.
- Provide an insertion/change summary.

DOCX fidelity must be tested against representative academic manuscripts.

Complex formatting must not be silently discarded.

## 8.8 Phase 4 completion gate

A researcher must be able to review citation recommendations, approve selected citations, and export a separate manuscript with the approved changes.

---

# 9. Phase 5 — Correction and Re-verification

**Priority: Medium**

## 9.1 Objective

Help researchers improve inaccurate, overgeneralized, or insufficiently supported claims while preserving their original meaning.

This is not an autonomous academic writing feature.

## 9.2 Requirement COR-001: Evidence-backed correction suggestions

For claims with identified problems, suggest revisions based on the available evidence.

Examples:

- Narrow an overly broad claim.
- Add a missing experimental condition.
- Correct an unsupported numerical statement.
- Remove an inaccurate implication.
- Distinguish correlation from causation.
- Acknowledge conflicting research.
- Replace an unsupported claim with a more cautious statement.

Each suggestion must include:

- Original claim.
- Proposed revision.
- Reason for the revision.
- Supporting evidence.
- Relevant limitations.
- Confidence.
- Unresolved uncertainties.

The system must not invent missing results or references.

## 9.3 Requirement COR-002: Before-and-after comparison

Display:

- Original text.
- Proposed text.
- Changed portions.
- Reason for each meaningful change.
- Evidence behind the proposed revision.

Researchers must be able to inspect the complete change before approval.

## 9.4 Requirement COR-003: Researcher approval

Provide three actions:

- Accept.
- Reject.
- Edit manually.

Accepted corrections must create a new document version.

Rejected corrections must remain in the audit history.

The original manuscript must remain recoverable.

## 9.5 Requirement COR-004: Re-verification

After a researcher approves a correction:

1. Update the relevant document block.
2. Create a new document version.
3. Identify the changed claim.
4. Re-extract or update the affected claim record.
5. Retrieve evidence where necessary.
6. Re-run verification.
7. Update the finding status.
8. Preserve the previous audit result.
9. Record the relationship between the original and revised claim.

Unchanged claims should not require unnecessary full-document reprocessing.

## 9.6 Requirement COR-005: Revision history

Maintain:

- Original document.
- Approved changes.
- Rejected suggestions.
- Manual edits.
- Previous audit results.
- Re-verification outcomes.
- Export history.

## 9.7 Phase 5 completion gate

A researcher must be able to approve a correction, re-verify the changed claim, inspect the new evidence-backed result, and export a revised manuscript without losing the original version.

---

# 10. Phase 6 — Productization

**Priority: After the core workflow is validated**

The initial implementation should remain simple.

Do not introduce distributed infrastructure before there is evidence that the workload requires it.

## 10.1 Requirement PROD-001: Application backend

Expose the existing Python research pipeline through a stable application API.

Responsibilities:

- Document upload.
- Document retrieval.
- Audit creation.
- Audit status.
- Finding retrieval.
- Evidence retrieval.
- Researcher review actions.
- Citation approval.
- Document version management.
- Export generation.

The API should call existing domain modules rather than duplicating research logic.

## 10.2 Requirement PROD-002: Background processing

Long-running audits must execute asynchronously.

Requirements:

- Job creation.
- Job status.
- Progress reporting.
- Failure reporting.
- Retry handling.
- Timeouts.
- Cancellation where safe.
- Idempotent processing.
- Per-run isolation.

A lightweight background worker is sufficient initially.

A distributed queue should be introduced only when actual throughput or reliability requirements justify it.

## 10.3 Requirement PROD-003: User authentication

Introduce authentication when the application becomes a multi-user service.

Requirements:

- User registration and login.
- Secure session management.
- Password recovery or supported identity provider.
- User-owned documents.
- Access control.
- Secure logout.

## 10.4 Requirement PROD-004: Data isolation and security

Documents and audit results must be isolated by user.

Requirements:

- Access-control checks for every document and audit operation.
- Secure storage of uploaded files.
- Secure handling of API keys.
- No API secrets in logs.
- File type and size validation.
- Safe document parsing.
- Protection against malicious uploads.
- Protection against SSRF in source URL resolution.
- Safe handling of untrusted content inside manuscripts and retrieved papers.
- Data deletion workflows.
- Retention policies.

External URLs must be treated as untrusted input.

The citation resolver must not be able to access internal network services, local files, cloud metadata endpoints, or other restricted resources.

## 10.5 Requirement PROD-005: Observability

Record:

- Audit execution duration.
- Provider latency.
- Retrieval failures.
- Parsing failures.
- Verification failures.
- LLM usage.
- Token consumption.
- Estimated cost.
- Retry counts.
- Job failures.

Do not log private manuscript content unnecessarily.

## 10.6 Requirement PROD-006: Usage and cost management

Track costs associated with:

- Academic provider requests.
- Full-text retrieval.
- LLM calls.
- Embedding generation.
- Storage.
- Processing.

Introduce usage limits only when real cost and user behavior data are available.

## 10.7 Phase 6 completion gate

- Multi-user isolation is tested.
- Long-running jobs are reliable.
- Security controls are implemented.
- Audit history is persistent.
- Costs are measurable.
- The application can be deployed and operated without manual developer intervention.

---

# 11. Functional Requirements Summary

| ID | Requirement | Priority | Phase |
|---|---|---|---|
| REQ-001 | Independent full-text evidence retrieval | Critical | 1 |
| REQ-002 | Separate source, quote, and entailment verification | Critical | 1 |
| REQ-003 | Passage-level evidence attribution | Critical | 1 |
| REQ-004 | Condition-aware verification | High | 1 |
| REQ-005 | Contradictory evidence discovery | High | 1 |
| REQ-006 | Reliable retrieval and verification evaluation | Critical | 1 |
| DOC-001 | Structured document representation | High | 2 |
| DOC-002 | Stable document block identifiers | High | 2 |
| DOC-003 | Document versioning and change detection | High | 2 |
| DOC-004 | Document anchor recovery | High | 2 |
| DOC-005 | Table-aware claim handling | Medium | 2 |
| UI-001 | Manuscript upload experience | High | 3 |
| UI-002 | Audit overview | High | 3 |
| UI-003 | Manuscript navigation | High | 3 |
| UI-004 | Claim review panel | High | 3 |
| UI-005 | Evidence inspection | High | 3 |
| UI-006 | Finding filters | Medium | 3 |
| UI-007 | Finding resolution | High | 3 |
| UI-008 | Audit history | Medium | 3 |
| CIT-001 | Citation gap identification | High | 4 |
| CIT-002 | Evidence-backed citation selection | High | 4 |
| CIT-003 | Additional citation styles | Medium | 4 |
| CIT-004 | Duplicate reference detection | Medium | 4 |
| CIT-005 | Approval-gated citation insertion | High | 4 |
| CIT-006 | DOCX export | High | 4 |
| COR-001 | Evidence-backed correction suggestions | High | 5 |
| COR-002 | Before-and-after comparison | High | 5 |
| COR-003 | Researcher approval | High | 5 |
| COR-004 | Claim re-verification | High | 5 |
| COR-005 | Revision history | High | 5 |
| PROD-001 | Application API | High | 6 |
| PROD-002 | Background processing | High | 6 |
| PROD-003 | Authentication | High | 6 |
| PROD-004 | Security and data isolation | Critical | 6 |
| PROD-005 | Observability | Medium | 6 |
| PROD-006 | Cost management | Medium | 6 |

---

# 12. Non-Functional Requirements

## 12.1 Reliability

- Failures must be visible and recoverable.
- A failed provider must not invalidate successful results from another provider.
- Audit outputs must not overwrite one another.
- Partial results must be distinguishable from completed audits.
- Every important finding must have traceable provenance.

## 12.2 Performance

Initial targets, to be validated through profiling:

- Normal document parsing should complete within a few seconds for typical manuscripts.
- The workspace should display previously completed audit results without rerunning verification.
- Large documents should be processed incrementally.
- Long-running research tasks must not block the interface.
- Retrieval and verification should support bounded concurrency.

These are engineering targets, not claims about current performance.

## 12.3 Reproducibility

Every audit must preserve relevant configuration:

- Model/provider.
- Model version where available.
- Retrieval configuration.
- Dataset or benchmark version where applicable.
- Source identifiers.
- Run timestamp.
- Document version.
- Verification settings.

## 12.4 Explainability

Every important finding must be explainable through:

- The original manuscript claim.
- Retrieved evidence.
- Source metadata.
- Evidence direction.
- Verification rationale.
- Conditions and limitations.
- Relevant uncertainty.

## 12.5 Privacy

Manuscripts may contain unpublished research.

The product must clearly communicate how documents are stored, processed, retained, and deleted.

Private manuscript content must not be used for unrelated purposes.

---

# 13. Explicitly Out of Scope

The following features must not be introduced merely to increase product scope.

- Generic AI chatbot.
- General-purpose research assistant.
- Essay generation.
- Paraphrasing and humanizing.
- Plagiarism detection.
- Social networking.
- Researcher profiles and public feeds.
- Unnecessary multi-agent orchestration.
- Autonomous manuscript rewriting.
- Automatic citation insertion without approval.
- Unnecessary microservices.
- Multiple LLM providers without a measurable reason.
- Decorative dashboards.
- Unverified research-quality scores.
- Complex PDF editing in the initial release.

A feature should be considered only if it directly improves evidence quality, manuscript auditing, researcher usability, or engineering reliability.

---

# 14. Technical Direction

The implementation should extend the existing Python architecture.

## 14.1 Recommended architecture

**Frontend**
- React.
- TypeScript.
- A maintainable component system.
- Document review and evidence inspection interface.

**Backend**
- Existing Python domain logic.
- FastAPI or an equivalent lightweight API layer when the workspace requires it.
- Background execution for long-running audits.

**Research engine**
- Existing ingestion modules.
- Existing literature providers.
- Existing retrieval modules.
- Existing research graph.
- Existing citation and verification modules.
- Extended structured document and evidence models.

**Persistence**
- Relational storage for users, documents, versions, audits, claims, findings, and review actions.
- Object storage for original and exported documents.
- Existing local cache can remain useful for development and research workflows.

**Infrastructure**
- Begin with a simple deployable architecture.
- Introduce a separate worker and queue when workload justifies it.
- Avoid microservices until there is a concrete scaling or ownership requirement.

## 14.2 Architectural constraint

The existing research engine must remain independent of the frontend.

The workspace should consume structured domain outputs through stable interfaces.

Business logic must not migrate into React components.

---

# 15. Data Model Requirements

The following entities describe the remaining domain model. Existing models should be extended where possible rather than duplicated.

| Entity | Purpose |
|---|---|
| Document | Represents the original uploaded manuscript |
| DocumentVersion | Stores a specific version of a manuscript |
| DocumentBlock | Represents a structured paragraph, heading, table, or other block |
| ClaimAnchor | Connects an extracted claim to its original document location |
| AuditRun | Represents one manuscript-auditing execution |
| EvidenceRecord | Stores a source passage and its provenance |
| VerificationRecord | Stores the evaluation of a claim or evidence passage |
| Finding | Represents an issue identified during auditing |
| ReviewAction | Stores a researcher's decision and notes |
| CitationRecommendation | Stores an evidence-backed citation proposal |
| ManuscriptRevision | Stores approved document changes |
| ExportArtifact | Stores generated output documents |

## Important data-model rules

1. Preserve existing claim IDs and source IDs where possible.
2. Keep model verdicts separate from researcher decisions.
3. Keep source identity separate from quote and entailment verification.
4. Keep retrieved candidate records separate from selected evidence records.
5. Preserve previous audit versions.
6. Make document and evidence provenance traceable.
7. Do not delete previous findings merely because a newer audit exists.

---

# 16. User Stories

## Research auditing

- As a researcher, I want to upload a manuscript and identify claims that require stronger evidence.
- As a researcher, I want DocuCheck to find academic sources independently rather than relying exclusively on my existing references.
- As a researcher, I want to inspect the exact passages behind each verification.
- As a researcher, I want to know when a claim is supported only under specific conditions.
- As a researcher, I want to discover credible contradictory findings.
- As a researcher, I want to know when the available evidence is insufficient.

## Manuscript review

- As a researcher, I want to navigate directly from a finding to its original manuscript location.
- As a researcher, I want to inspect supporting and contradicting evidence side by side.
- As a researcher, I want to mark findings as accepted, rejected, or unresolved.
- As a researcher, I want my review decisions preserved separately from AI conclusions.

## Citation completion

- As a researcher, I want recommendations for citations that actually support my claims.
- As a researcher, I want to approve citations before insertion.
- As a researcher, I want to export a separate DOCX containing approved changes.

## Corrections

- As a researcher, I want suggested corrections to be grounded in retrieved evidence.
- As a researcher, I want to compare the original and proposed wording.
- As a researcher, I want to approve or reject every correction.
- As a researcher, I want revised claims to be re-verified.

---

# 17. Success Metrics

Success must be measured through research quality and actual researcher behavior, not feature count.

## 17.1 Research engine metrics

- Retrieval Recall@K.
- MRR and nDCG.
- Passage-level entailment accuracy.
- Evidence-direction accuracy.
- Macro-F1.
- Confidently-wrong rate.
- Abstention quality.
- Condition mismatch detection accuracy.
- Citation verification accuracy.

## 17.2 Product metrics

- Manuscripts successfully audited.
- Percentage of audits completed.
- Percentage of findings inspected.
- Percentage of findings resolved.
- Time required to review a manuscript.
- Citation recommendations accepted.
- Correction suggestions accepted.
- Re-verification success rate.
- Repeat usage.

## 17.3 Trust metrics

- Percentage of findings with inspectable evidence.
- Percentage of recommendations with complete provenance.
- Researcher-reported false positives.
- Researcher-reported false negatives.
- Researcher agreement with evidence attribution.
- Percentage of findings marked as insufficient evidence.

A high abstention rate is not automatically bad, and a low abstention rate is not automatically good.

The goal is calibrated, defensible verification.

---

# 18. Product Validation Plan

Before investing heavily in a commercial workspace, validate the research workflow with actual researchers.

## Stage 1: Expert review

Recruit 5–10 researchers or research students.

Ask them to provide representative manuscripts or claim sets they are permitted to share.

Observe:
- Which findings they consider useful.
- Which findings they consider incorrect.
- Whether they trust the evidence.
- Whether the source passages save them time.
- Which parts of the workflow they would use again.

## Stage 2: Comparative evaluation

Compare DocuCheck's findings against manual review.

Measure:
- Correctly identified unsupported claims.
- Missed contradictions.
- Incorrect support decisions.
- Condition mismatch detection.
- Time saved.

## Stage 3: Workflow validation

Give participants access to the review experience.

Observe whether they can:
- Understand findings without assistance.
- Navigate to source evidence.
- Resolve findings.
- Identify false positives.
- Complete a manuscript audit.

## Stage 4: Willingness-to-pay validation

Only after users demonstrate recurring value, test:

- Individual researcher plans.
- Student plans.
- Research group or laboratory plans.
- Institutional interest.

Do not build billing infrastructure before validating willingness to pay.

---

# 19. Risks and Mitigation

| Risk | Impact | Mitigation |
|---|---|---|
| Incorrect semantic verification | Critical | Passage-level attribution, independent evaluation, conservative verdicts |
| Incomplete academic full text | High | Explicit availability states and source limitations |
| False contradiction detection | High | Condition-aware comparison and evidence inspection |
| Poor document anchor stability | High | Structured blocks, hashes, versioning, anchor recovery |
| DOCX formatting loss | High | Representative document tests and non-destructive exports |
| Excessive LLM cost | Medium | Bounded retrieval, caching, selective verification |
| Provider rate limits | Medium | Retry policies, caching, provider isolation |
| Researcher distrust | Critical | Provenance, transparent uncertainty, human approval |
| Scope expansion | High | Strict phased roadmap and explicit non-priorities |
| Sensitive manuscript exposure | Critical | Access control, secure storage, retention and deletion policies |

---

# 20. Recommended Development Order

The following sequence is the implementation plan.

## Milestone 1 — Make verification trustworthy

Deliver:
- Separate source, quote, and entailment verification.
- Passage-level attribution.
- Full-text retrieval foundation.
- Retrieval metric separation.
- Improved evaluation benchmark.

**Exit condition:** A claim verdict can be traced to individually evaluated evidence passages.

## Milestone 2 — Understand manuscripts structurally

Deliver:
- Structured DOCX parsing.
- Stable block identifiers.
- Claim anchors.
- Versioning.
- Change detection.
- Anchor recovery.

**Exit condition:** Existing findings can be connected to the correct manuscript content after ordinary edits.

## Milestone 3 — Build the audit workspace

Deliver:
- Upload experience.
- Audit overview.
- Manuscript viewer.
- Claim review.
- Evidence inspection.
- Finding resolution.
- Audit history.

**Exit condition:** A researcher can review a complete audit without using developer tools.

## Milestone 4 — Complete citations

Deliver:
- Citation gap identification.
- Evidence-backed recommendations.
- Additional citation styles.
- Duplicate reference detection.
- Approval-gated insertion.
- DOCX export.

**Exit condition:** A researcher can approve and export citation changes without losing the original manuscript.

## Milestone 5 — Add corrections

Deliver:
- Evidence-backed correction suggestions.
- Before-and-after comparison.
- Accept/reject/edit actions.
- Re-verification.
- Revision history.

**Exit condition:** A corrected claim can be traced to its original version, approved change, and new verification result.

## Milestone 6 — Productize

Deliver:
- API.
- Background jobs.
- Authentication.
- Data isolation.
- Secure document storage.
- Observability.
- Deployment.

**Exit condition:** The product can support real users reliably and securely.

---

# 21. Final Product Definition

DocuCheck should ultimately provide one coherent workflow:

**Upload → Understand → Audit → Inspect Evidence → Resolve Findings → Complete Citations → Correct → Re-verify → Export**

The product's central value is not that it uses AI to read research papers.

Its value is that it helps researchers establish whether the statements in their manuscripts are defensible against independently discovered academic evidence.

The product should never pretend that a claim is verified simply because an AI model found a relevant paper.

It should be able to say:

- This passage supports the claim.
- This passage contradicts the claim.
- The evidence supports the claim only under these conditions.
- The literature contains conflicting findings.
- The available sources do not establish the claim.
- The source could not be independently verified.

That honesty is a product capability, not a limitation.

**The priority is to build a research engine that researchers trust before building a large platform around it.**
