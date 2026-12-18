# DocuCheck Eval Harness

Measures verification quality on a fixed claim set so every change is accountable.

## Quick start

```bash
# Run the heuristic baseline (no API keys needed)
python -m evals.run_eval --dataset evals/data/smoke.jsonl

# Run with LLM enabled (requires GEMINI_API_KEY)
python -m evals.run_eval --dataset evals/data/smoke.jsonl --provider gemini

# Run the committed public SciFact development holdout
python -m evals.run_eval --dataset evals/data/public/scifact_dev.jsonl \
  --provider heuristic --notes "Public SciFact dev holdout baseline"

# Run the 2026 scientific-verification benchmark
python -m evals.run_eval --dataset evals/data/public/gendata_2026.jsonl \
  --provider heuristic --notes "Public 2026 GenData scientific verification baseline"

# Run with independent live retrieval from OpenAlex (the default provider)
python -m evals.run_eval --dataset evals/data/public/scifact_dev.jsonl \
  --provider heuristic --context-mode independent --retrieval-source openalex \
  --resolve-citations \
  --notes "Independent retrieval evaluation"

# Run the evaluation-only candidate reranking experiment
python -m evals.run_eval --dataset evals/data/smoke.jsonl \
  --provider heuristic --context-mode independent --retrieval-source openalex \
  --candidate-ranker tfidf \
  --notes "Evaluation-only TF-IDF candidate reranking experiment"

# Run baseline/reranked shadow verification with baseline fallback
python -m evals.run_eval --dataset evals/data/smoke.jsonl \
  --provider heuristic --context-mode independent --retrieval-source openalex \
  --candidate-ranker shadow_tfidf \
  --notes "Shadow reranking safety evaluation"

# Reproduce the old deterministic gold-evidence fixture explicitly
python -m evals.run_eval --dataset evals/data/smoke.jsonl \
  --context-mode gold --notes "Gold context plumbing baseline"
```

Results are written to `outputs/evals/<timestamp>/`.

## Dataset format (JSONL)

One claim per line:

```json
{
  "id": "claim_001",
  "domain": "machine_learning",
  "document_id": "doc_001",
  "claim": "The intervention reduced mortality by 20%.",
  "gold_label": "supported",
  "gold_evidence": [
    {
      "source_id": "paper_001",
      "source_title": "...",
      "url": "...",
      "quote": "Exact passage.",
      "location": {"page": 3, "char_start": 1200, "char_end": 1320},
      "direction": "supporting"
    }
  ],
  "allowed_sources": ["paper_001"],
  "notes": "Why this label was chosen."
}
```

Labels: `supported`, `refuted`, `unverifiable`.

## Metrics

| Metric | Definition |
|--------|-----------|
| Accuracy | Correct verdicts / total |
| Per-class P/R/F1 | For supported, refuted, unverifiable |
| Confidently-wrong rate | Wrong + confidence > threshold |
| Abstention rate | % predicted unverifiable |
| Retrieval recall@k | Gold evidence IDs present in the predicted evidence IDs (when labels exist) |
| Candidate retrieval recall@k | Gold sources matched by canonical identity in the independently retrieved candidate paper IDs |
| Candidate MRR | Mean reciprocal rank of the first independently retrieved candidate matching a gold source |
| Candidate nDCG | Rank-sensitive quality of independently retrieved candidates after source identity matching |
| Shadow disagreement rate | Claims where baseline and reranked verdicts differ |
| Shadow fallback rate | Claims where the reranked result was rejected in favor of baseline |
| Evidence-direction accuracy | Correct supporting/contradicting/neutral labels for matched evidence |
| Citation link-resolution rate | Resolved checked URLs / checked URLs; `null` when checks are disabled |
| Quote-verification rate | Exact quotes confirmed in fetched source responses / checked quotes; `null` when disabled |
| Full-text coverage | Retrieved candidates with extracted public full text / candidates with availability status |

## Output structure

```
outputs/evals/<timestamp>/
  config.json      — git SHA, dataset, provider, thresholds
  predictions.jsonl — per-claim prediction with confidence
  metrics.json     — all computed metrics
```

`outputs/evals/index.jsonl` — one summary row per run.
`evals/results/CHANGELOG.md` — curated metrics changelog for resume/demo.

The default runner uses no context, so it measures an empty-context abstention
baseline. `--context-mode gold` is available only as a deterministic plumbing
fixture; its retrieval recall is not a claim about a production retriever.
`--context-mode independent` queries an academic provider using the claim text
and prefers bounded public PDF passages when OpenAlex exposes a full-text URL.
Candidates without usable full text fall back to explicitly labelled abstract
context. OpenAlex is the default provider because it is keyless and avoids
coupling the smoke run to Semantic Scholar rate limits. Use
`--retrieval-source combined` to exercise the existing combined
Semantic Scholar/OpenAlex pipeline. Add `--resolve-citations` to record URL
resolution and exact quote verification; reachable URLs without a matching
quote or independent entailment remain review-gated.

Candidate retrieval metrics use canonical source identities (DOI, OpenAlex,
arXiv, Semantic Scholar, and normalized title fallback). They are intentionally
separate from selected-evidence recall: a verifier can fail to select evidence
even when retrieval returned a matching paper. Identity matching improves the
diagnostic value of retrieval metrics, but does not establish that a passage
supports or contradicts a claim.

## Public dataset

`evals/data/public/scifact_dev.jsonl` is a normalized copy of the official
AllenAI SciFact dev split. `evals/data/public/README.md` records the source,
licenses, label mapping, and the exact importer command. The dev split is the
holdout used for the baseline; the normalized train split is available for
development only. The official unlabeled test split is intentionally not
included in the scored dataset.

Use `--resolve-citations` only when network access is intended:

```bash
python -m evals.run_eval --dataset evals/data/smoke.jsonl \
  --provider heuristic --resolve-citations
```
