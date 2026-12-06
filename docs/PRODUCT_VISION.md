# DocuCheck Product Vision

## Positioning

DocuCheck is an AI-powered research auditing and manuscript intelligence platform.
Its positioning is: **“From research auditing to evidence-verified manuscripts.”**

The product is for researchers, students, and other evidence-heavy authors who need to know whether claims in a manuscript are supported by credible academic evidence. Its primary differentiation is connecting individual manuscript claims to independently retrieved, traceable passages—not merely finding semantically similar papers or generating prose.

## Long-term user workflow

1. Upload a manuscript.
2. Understand its structure and extract research claims.
3. Identify claims that require supporting evidence.
4. Independently discover relevant academic literature.
5. Retrieve actual passages from relevant sources.
6. Classify evidence as supporting, partially supporting, contradicting, or insufficient.
7. Identify citation gaps and manuscript issues.
8. Explain every finding with provenance and uncertainty.
9. Let the researcher review and resolve findings.
10. Eventually insert approved citations, generate bibliographies, suggest corrections, and re-verify revisions.
11. Export an evidence-backed manuscript.

This is a staged direction, not a claim that every step is implemented today.

## Product philosophy

DocuCheck is not a generic research chatbot, basic RAG application, essay writer, paraphraser, generic citation generator, summarizer, or collection of unrelated agents. It is an evidence-intelligence and manuscript-auditing system.

The system must distinguish a paper that discusses a topic from one that actually supports a claim, supports it only under conditions, contradicts it, or fails to establish it. Semantic similarity is not evidential support.

## Non-negotiable principles

- Evidence before generation: recommendations require inspected evidence where accessible.
- Independent retrieval: normal evaluation must not give verification the gold evidence.
- Responsible uncertainty: abstain with `UNVERIFIABLE` or `INSUFFICIENT_EVIDENCE` when warranted.
- Source provenance: preserve identifiers, metadata, URLs/DOIs, passages, locations, and retrieval/verification metadata.
- Human control: corrections and citation insertions must be reviewable, reversible, and approved.
- Reproducibility: record model versions, retrieval settings, datasets, and relevant configuration.
- Simplicity: prefer understandable modules over unnecessary agents, abstractions, microservices, or dependencies.

## Current product boundary

The existing product is a local Python research pipeline with ingestion, claim extraction, academic retrieval, passage evidence, verification, traces, and Markdown/JSON reporting. The researcher-facing workspace, durable document anchors, approved manuscript editing, and full re-verification workflow remain roadmap work. Documentation must not imply that future capabilities already exist.
