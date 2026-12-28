<div align="center">

# DocuCheck

### From research auditing to evidence-verified manuscripts.

Research claims deserve more than plausible citations. DocuCheck is a local Python research pipeline that connects manuscript claims to traceable academic evidence, helping researchers inspect support, contradiction, uncertainty, and citation readiness.

[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Local tests](https://img.shields.io/badge/local%20tests-112%20passed-2ea44f?logo=pytest&logoColor=white)](tests/)
[![Repository](https://img.shields.io/badge/repository-aryash45%2Fdocucheck-181717?logo=github&logoColor=white)](https://github.com/aryash45/docucheck)

</div>

> **Project status:** research prototype / local Python pipeline. Ingestion, literature, evidence, verification, citation-safety, reporting, and evaluation modules are implemented. A web UI, hosted API, multi-user service, and silent manuscript editing are not implemented.

## Why DocuCheck exists

Finding a relevant paper is not the same as finding evidence for a claim.

- A paper can discuss a topic without supporting a specific statement.
- A bibliographically valid citation can still be semantically inappropriate.
- Contradictory findings, missing conditions, and weak passages matter.
- Researchers need exact, inspectable evidence—not confident-looking references generated from similarity alone.

DocuCheck focuses on the connection between an individual manuscript claim and the passage-level evidence used to assess it.

## How it works

~~~mermaid
flowchart LR
    A[Manuscript or research topic] --> B[Parse and normalize]
    B --> C[Extract claims]
    C --> D[Build ResearchState]
    T[Research query] --> E[Semantic Scholar + OpenAlex]
    E --> F[Normalized papers and local cache]
    F --> D
    D --> G[ResearchGraph]
    G --> H[Retrieve passages]
    H --> I[Review evidence direction]
    I --> J[Verify claim]
    J --> K[Structured trace and verdict]
    K --> L[Markdown / JSON reports]
    K --> M[Fail-closed citation proposal]
~~~

Implemented stages are ingestion, claim extraction, academic metadata retrieval, passage evidence, conservative verification, and structured reporting. A researcher-facing workspace, stable document anchors, approved citation insertion, and correction/re-verification are roadmap work.

## Implemented capabilities

| Area | Current capability |
| --- | --- |
| Document ingestion | PDF, DOCX, Markdown, and TXT parsing with normalized text, page information where available, and parser warnings. |
| Claim extraction | Bounded research-claim extraction with preserved claim IDs in fact-check-only mode. |
| Academic discovery | Semantic Scholar and OpenAlex adapters with normalized paper metadata and a local FAISS cache. |
| Passage evidence | Lexical retrieval plus optional dense retrieval; records retain source IDs, quotes, locations, direction, and scores. |
| Verification | Conservative SUPPORTED, REFUTED, and UNVERIFIABLE verdicts with confidence, review flags, and direction checks. |
| Citation safety | Fail-closed citation proposals requiring clean evidence, source identity, URL, location, and exact quote verification. APA formatting is implemented. |
| Traceability | Structured state, node traces, status/error handling, optional checkpoints, and per-run output directories. |
| Reports | Markdown scaffold, fact-check card, sources output, and structured JSON state. |
| Evaluation | JSONL harness with accuracy, per-class precision/recall/F1, confidently-wrong rate, abstention, retrieval recall, direction accuracy, and citation link metrics. |

## Architecture

~~~mermaid
flowchart TD
    DOC[PDF / DOCX / Markdown / TXT] --> PARSER[DocumentParser]
    PARSER --> INGEST[IngestionPipeline]
    INGEST --> CLAIMS[Document claims]

    TOPIC[Research topic] --> LIT[LiteraturePipeline]
    LIT --> SS[Semantic Scholar]
    LIT --> OA[OpenAlex]
    SS --> PAPERS[Normalized Paper records]
    OA --> PAPERS
    PAPERS --> CACHE[FAISS cache]

    CLAIMS --> STATE[ResearchState]
    PAPERS --> STATE
    STATE --> GRAPH[ResearchGraph]
    GRAPH --> PLAN[Planner]
    PLAN --> EXEC[Executor]
    EXEC --> VERIFY[Verifier]
    VERIFY --> EXTRACT[Claim extractor]
    EXTRACT --> FACT[Fact checker]
    STATE --> PASSAGES[PassageRetriever / HybridPassageRetriever]
    PASSAGES --> FACT

    FACT --> RESULT[ClaimVerification + PassageEvidence]
    RESULT --> REPORT[ScaffoldWriter: Markdown / JSON]
    RESULT --> CITE[Citation proposals]
~~~

The graph is a small pure-Python state machine. The fact-check-only path accepts a pre-populated ResearchState, preserving ingested claims and IDs while bypassing research-scaffold nodes.

## Technology stack

| Layer | Technologies in this repository |
| --- | --- |
| Language | Python 3.11+ |
| LLM assistance | Gemini 1.5 Flash REST integration with deterministic heuristic fallbacks |
| Academic sources | Semantic Scholar API and OpenAlex API |
| Retrieval | Lexical passage retrieval, optional sentence-transformers dense retrieval, FAISS, NumPy |
| Documents | PyMuPDF, python-docx, built-in text/Markdown parsing |
| Sandboxed execution | Optional E2B cloud execution; local subprocess execution is opt-in for development/tests |
| Quality | Pytest with local tests by default and separately marked integration tests |

There is no frontend, FastAPI service, authentication layer, queue, tenant database, or deployment configuration in the repository.

## Installation

### Prerequisites

- Python 3.11 or newer
- Git
- Optional: GEMINI_API_KEY, SEMANTIC_SCHOLAR_API_KEY, E2B_API_KEY

### Setup

~~~bash
git clone https://github.com/aryash45/docucheck.git
cd docucheck

python -m venv venv
# macOS / Linux
source venv/bin/activate
# Windows PowerShell: .\venv\Scripts\Activate.ps1

python -m pip install --upgrade pip
python -m pip install -r requirements.txt
~~~

Copy .env.example to .env when configuring credentials:

~~~bash
# macOS / Linux
cp .env.example .env

# Windows PowerShell
Copy-Item .env.example .env
~~~

No API key is required for the deterministic local suite or heuristic evaluation path. Without E2B, code execution is disabled by default; set DOCUCHECK_ALLOW_LOCAL_SANDBOX=1 only in a controlled development environment.

## Quick start

DocuCheck is currently used as a Python API:

~~~python
from src.ingestion.pipeline import IngestionPipeline
from src.literature.fetcher import LiteraturePipeline
from src.tree.graph import ResearchGraph
from src.writer.scaffold_writer import ScaffoldWriter

topic = "transformer language models"
papers = LiteraturePipeline().fetch(topic, limit_per_source=5)

state = IngestionPipeline(max_claims=30).run(
    "path/to/manuscript.pdf",
    topic=topic,
    papers=papers,
)
state = ResearchGraph().run_fact_check_only(state)
result = ScaffoldWriter(output_dir="outputs").write_from_state(state)

print(result.summary())
~~~

The writer creates three Markdown artifacts in a UUID-scoped output directory: a research scaffold, fact-check card, and sources report. With no literature corpus, results are expected to be mostly UNVERIFIABLE.

For topic-first research:

~~~python
from src.literature.fetcher import LiteraturePipeline
from src.tree.graph import ResearchGraph
from src.writer.scaffold_writer import ScaffoldWriter

papers = LiteraturePipeline().fetch("quantum error correction", limit_per_source=5)
evidence_map = ResearchGraph(budget_usd=0.50, max_angles=3).run(
    topic="quantum error correction",
    papers=papers,
)
print(ScaffoldWriter(output_dir="outputs").write(evidence_map, papers).summary())
~~~

## Evaluation and benchmarks

The deterministic evaluation harness defaults to `context_mode=none`, an empty-context abstention baseline. `context_mode=gold` is an oracle-assisted plumbing fixture and must not be treated as independent retrieval performance. `context_mode=independent` uses OpenAlex by default with the claim text as the query; `--retrieval-source combined` exercises the existing Semantic Scholar/OpenAlex pipeline. With `--resolve-citations`, the harness also records URL resolution and exact quote-verification rates.

### Latest current-main run

Recorded on 2026-12-06 against commit daab580:

| Dataset | Claims | Accuracy | Macro-F1 | Confidently wrong | Abstention | Retrieval recall |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GenData 2026 | 150 | 42.00% | 19.72% | 0.00% | 100.00% | 0.00% |
| SciFact dev | 300 | 37.33% | 18.12% | 0.00% | 100.00% | 0.00% |

This is a production-like no-context baseline, not a production-quality claim. The current heuristic abstains on every claim when no evidence context is supplied.

### Historical reference: c909d4b

The historical results are preserved in evals/results/CHANGELOG.md, but are not directly comparable. Inspection of c909d4b:evals/run_eval.py shows that the historical runner supplied gold evidence as context by default:

| Dataset | Accuracy | Macro-F1 | Confidently wrong | Abstention | Retrieval recall |
| --- | ---: | ---: | ---: | ---: | ---: |
| GenData 2026 | 68.00% | 47.81% | 0.00% | 70.00% | 98.00% |
| SciFact dev | 72.00% | 58.76% | 6.00% | 48.67% | 97.53% |

Those retrieval numbers measure retrieval from an oracle-provided evidence pool, not independent discovery from the claim. The OpenAlex-first independent path is now available for bounded smoke evaluation; its results should be interpreted separately because provider coverage and full-text access remain limited.

~~~bash
python -m evals.run_eval --dataset evals/data/public/gendata_2026.jsonl --provider heuristic
python -m evals.run_eval --dataset evals/data/public/scifact_dev.jsonl --provider heuristic

# Independent provider-backed retrieval evaluation
python -m evals.run_eval --dataset evals/data/public/scifact_dev.jsonl --provider heuristic --context-mode independent --retrieval-source openalex --resolve-citations
~~~

Results are written to outputs/evals/<timestamp>/; curated history is in evals/results/CHANGELOG.md.

The first OpenAlex-first smoke run on 2026-12-09 scored 13.33% accuracy and
11.43% macro-F1 across 15 claims, with 80.00% abstention, 55.56% URL
resolution, and 55.56% exact quote verification. This is a diagnostic smoke
result, not a production-quality benchmark.

## Example evidence shape

The committed evals/data/smoke.jsonl fixture contains this claim/evidence pair. It is a dataset fixture, not a fresh model prediction:

~~~json
{
  "claim": "BERT is trained using a left-to-right language modelling objective only.",
  "gold_label": "refuted",
  "gold_evidence": [{
    "source_id": "devlin2018",
    "source_title": "BERT: Pre-training of Deep Bidirectional Transformers",
    "quote": "BERT is designed to pre-train deep bidirectional representations by jointly conditioning on both left and right context.",
    "direction": "contradicting",
    "location": {"page": 1}
  }]
}
~~~

Runtime records also include confidence, review flags, citation status, and provenance. Similarity alone never makes a claim citation-eligible.

## Project status and roadmap

### Implemented

- PDF, DOCX, Markdown, and TXT parsing.
- Claim extraction and fact-check-only ingestion.
- Semantic Scholar and OpenAlex search with caching.
- Passage retrieval, evidence direction, review flags, and conservative verdicts.
- Graph tracing, status/error handling, optional checkpoints, and per-run outputs.
- Fail-closed citation proposals and APA bibliography entries in structured output.
- Public JSONL evaluation harness and regression-tested local suite.

### In progress / highest-priority reliability work

- Source-backed quote and entailment verification.
- Independent retrieval evaluation against reachable provider context.
- Separate retrieval, verification, and end-to-end audit measurements.
- Calibration that improves coverage without converting abstention into unsupported confidence.

### Planned

1. Research engine reliability.
2. Structured document intelligence with stable blocks, anchors, hashes, and versioning.
3. Manuscript auditing workspace.
4. Evidence-backed citation recommendations.
5. Approval-gated citation insertion, broader styles, duplicate detection, and DOCX export.
6. Evidence-backed corrections and re-verification.

See the product vision at docs/PRODUCT_VISION.md, roadmap at docs/ROADMAP.md, and architecture at docs/ARCHITECTURE.md.

## Design principles

- **Evidence before generation:** inspect passages before recommending support.
- **Independent retrieval:** keep retrieval quality separate from oracle-context verification.
- **Explainable verification:** preserve IDs, quotes, locations, direction, and review flags.
- **Responsible abstention:** UNVERIFIABLE is preferable to manufactured certainty.
- **Source provenance:** retain enough metadata to audit a finding and its citation.
- **Human control:** do not silently overwrite a researcher’s manuscript.
- **Reproducible evaluation:** record datasets, settings, context mode, and configuration.

## Testing

The default Pytest configuration excludes tests marked integration, which may call live APIs or load/download ML models:

~~~bash
python -m pytest
python -m pytest -vv
python -m pytest tests/test_tree.py
python -m pytest -m integration
~~~

The latest recorded local baseline is 112 passed, 4 deselected, 6 warnings. This is a local snapshot, not hosted CI status.

## Contributing

1. Read AGENTS.md and relevant project documents.
2. Inspect callers, tests, and feature-preservation requirements before changing behavior.
3. Make the smallest coherent change that advances the current roadmap.
4. Add regression tests for bugs and behavior changes.
5. Run focused tests and the full local suite.
6. For eval changes, state whether context is independent or gold/oracle-assisted.
7. Update architecture, roadmap, or engineering history when project state changes.

Do not add unrelated agents, generic chatbot behavior, unnecessary services, or features solely to increase feature count.

## Limitations

- This is a local Python pipeline, not a hosted production service.
- Provider results and full-text access depend on APIs, rate limits, licensing, and source availability.
- Passage retrieval can identify local evidence, but citation proposals remain review-gated until source and quote verification succeeds.
- The current no-context heuristic evaluation abstains broadly; historical retrieval recall is not independent retrieval evidence.
- PDF auditing is supported, but complex PDF editing is not.
- Stable document anchors, a review workspace, citation insertion, broader styles, and correction/re-verification are planned.
- Dense retrieval may download all-MiniLM-L6-v2; set DOCUCHECK_ENABLE_DENSE_RETRIEVAL=0 for constrained/offline environments.
- No LICENSE file is currently present; add one before distributing as open-source software.

## Documentation

- [AGENTS.md](AGENTS.md) — persistent engineering instructions.
- [docs/PRODUCT_VISION.md](docs/PRODUCT_VISION.md) — product positioning and principles.
- [docs/ROADMAP.md](docs/ROADMAP.md) — phased priorities.
- [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) — current architecture.
- [docs/FEATURE_PRESERVATION.md](docs/FEATURE_PRESERVATION.md) — regression contract.
- [docs/ENGINEERING_LOG.md](docs/ENGINEERING_LOG.md) — verified work and open risks.
- [evals/README.md](evals/README.md) — evaluation commands and metric definitions.

## License

No license file is currently present. Do not assume an open-source license until one is added.
