# DocuCheck Eval Metrics Changelog

Curated record of eval runs for resume/demo. Only measured values after the harness exists.

| Date | Git SHA | Dataset | Provider | Change | Accuracy | F1 Macro | Conf-Wrong | Abstention | Notes |
|------|---------|---------|----------|--------|----------|----------|------------|------------|-------|
| *(run `python -m evals.run_eval` to populate)* | | | | | | | | | |
| 2026-11-08 | c0d9a13 | smoke.jsonl | heuristic | Phase 1 complete: deterministic heuristic baseline with evidence-ID recall | 0.6000 | 0.4398 | 0.0667 | 0.4667 | retrieval_recall=0.6154 (13 claims) |
| 2026-11-10 | 177ec74 | smoke.jsonl | heuristic | Phase 2 passage retrieval and direction baseline | 0.6667 | 0.5761 | 0.0000 | 0.3333 | retrieval_recall=0.0 (13 claims) |
| 2026-11-10 | 177ec74 | smoke.jsonl | heuristic | Phase 2 passage retrieval and direction baseline (fixed source IDs) | 0.6667 | 0.5761 | 0.0000 | 0.3333 | retrieval_recall=0.9231 (13 claims) |
| 2026-11-10 | 177ec74 | smoke.jsonl | heuristic | Phase 2 citation-enabled baseline | 0.6667 | 0.5761 | 0.0000 | 0.3333 | retrieval_recall=0.9231 (13 claims) |
| 2026-11-10 | 5cd13a1 | scifact_dev.jsonl | heuristic | Public SciFact dev holdout baseline | 0.7633 | 0.6314 | 0.0767 | 0.4233 | retrieval_recall=0.9753 (188 claims) |
| 2026-11-10 | e23f0d9 | gendata_2026.jsonl | heuristic | Public 2026 GenData scientific verification baseline | 0.3800 | 0.2546 | 0.1000 | 0.1400 | retrieval_recall=0.98 (150 claims) |
| 2026-11-22 | ba95aca | gendata_2026.jsonl | heuristic | Phase 3 review-layer baseline | 0.3800 | 0.2546 | 0.1000 | 0.1400 | retrieval_recall=0.98 (150 claims) |
| 2026-11-22 | ba95aca | scifact_dev.jsonl | heuristic | Phase 3 review-layer baseline | 0.7333 | 0.6055 | 0.0633 | 0.4667 | retrieval_recall=0.9753 (188 claims) |
| 2026-11-22 | ba95aca | gendata_2026.jsonl | heuristic | Phase 3 calibration baseline | 0.3800 | 0.2546 | 0.1000 | 0.1400 | retrieval_recall=0.98 (150 claims) |
| 2026-11-22 | ba95aca | scifact_dev.jsonl | heuristic | Phase 3 calibration baseline | 0.7367 | 0.6082 | 0.0633 | 0.4633 | retrieval_recall=0.9753 (188 claims) |
| 2026-11-22 | ba95aca | gendata_2026.jsonl | heuristic | Phase 3 calibration baseline | 0.3800 | 0.3013 | 0.0000 | 0.3000 | retrieval_recall=0.98 (150 claims) |
| 2026-11-22 | ba95aca | scifact_dev.jsonl | heuristic | Phase 3 calibration baseline | 0.7267 | 0.5998 | 0.0600 | 0.4767 | retrieval_recall=0.9753 (188 claims) |
| 2026-11-22 | a43f2da | gendata_2026.jsonl | heuristic | Phase 3 condition-aware baseline | 0.3800 | 0.3142 | 0.0000 | 0.4000 | retrieval_recall=0.98 (150 claims) |
| 2026-11-22 | a43f2da | scifact_dev.jsonl | heuristic | Phase 3 condition-aware baseline | 0.7200 | 0.5876 | 0.0600 | 0.4867 | retrieval_recall=0.9753 (188 claims) |
| 2026-11-24 | c909d4b | gendata_2026.jsonl | heuristic | Structured evidence calibration | 0.6800 | 0.4781 | 0.0000 | 0.7000 | retrieval_recall=0.98 (150 claims) |
| 2026-11-24 | c909d4b | scifact_dev.jsonl | heuristic | Structured evidence calibration | 0.7200 | 0.5876 | 0.0600 | 0.4867 | retrieval_recall=0.9753 (188 claims) |
| 2026-12-06 | daab580 | gendata_2026.jsonl | heuristic | Fresh current-main GenData 2026 evaluation | 0.4200 | 0.1972 | 0.0000 | 1.0000 | retrieval_recall=0.0 (150 claims) |
| 2026-12-06 | daab580 | scifact_dev.jsonl | heuristic | Fresh current-main SciFact dev evaluation | 0.3733 | 0.1812 | 0.0000 | 1.0000 | retrieval_recall=0.0 (188 claims) |
| 2026-12-06 | daab580 | gendata_2026.jsonl | heuristic | Fresh current-main GenData 2026 gold-context lexical comparison | 0.4200 | 0.1972 | 0.0000 | 1.0000 | retrieval_recall=0.98 (150 claims) |
| 2026-12-06 | daab580 | scifact_dev.jsonl | heuristic | Fresh current-main SciFact dev gold-context lexical comparison | 0.3933 | 0.2393 | 0.0000 | 0.9600 | retrieval_recall=0.9753 (188 claims) |
| 2026-12-09 | b7b8ea1 | gendata_2026.jsonl | heuristic | Fresh post-quote-gate GenData no-context evaluation | 0.4200 | 0.1972 | 0.0000 | 1.0000 | retrieval_recall=0.0 (150 claims) |
| 2026-12-09 | b7b8ea1 | scifact_dev.jsonl | heuristic | Fresh post-quote-gate SciFact no-context evaluation | 0.3733 | 0.1812 | 0.0000 | 1.0000 | retrieval_recall=0.0 (188 claims) |
| 2026-12-09 | b7b8ea1 | smoke.jsonl | heuristic | OpenAlex-first independent retrieval smoke | 0.1333 | 0.1143 | 0.1333 | 0.8000 | retrieval_recall=0.0 (13 claims) |
| 2026-12-15 | e97acde | smoke.jsonl | heuristic | OpenAlex public full-text verification slice | 0.2000 | 0.1944 | 0.0000 | 0.9333 | retrieval_recall=0.0 (13 claims) |
| 2026-12-15 | 3eca4bd | smoke.jsonl | heuristic | OpenAlex public full-text verification slice hardened | 0.2000 | 0.1944 | 0.0000 | 0.9333 | retrieval_recall=0.0 (13 claims) |
| 2026-12-18 | 21cfb3c | smoke.jsonl | heuristic | Identity-aware candidate retrieval evaluation (corrected recall) | 0.2000 | 0.1944 | 0.0000 | 0.9333 | retrieval_recall=0.0 (13 claims); candidate_recall=0.0769; candidate_mrr=0.0769; candidate_ndcg=0.0769 |
| 2026-12-18 | d97340e | smoke.jsonl | heuristic | Evaluation-only TF-IDF candidate reranking experiment | 0.2000 | 0.1841 | 0.0667 | 0.8667 | retrieval_recall=0.0 (13 claims); candidate_recall=0.1538; candidate_mrr=0.1538; candidate_ndcg=0.1538 |
| 2026-12-18 | d97340e | smoke.jsonl | heuristic | Shadow reranking safety evaluation with baseline fallback | 0.2000 | 0.1944 | 0.0000 | 0.9333 | retrieval_recall=0.0 (13 claims); candidate_recall=0.1538; candidate_mrr=0.1538; candidate_ndcg=0.1538 |
| 2026-12-23 | 5d53514 | smoke.jsonl | heuristic | Fresh selective shared-pool shadow evaluation | 0.2667 | 0.2619 | 0.0667 | 0.8000 | retrieval_recall=0.0 (13 claims); candidate_recall=0.0769; candidate_mrr=0.0769; candidate_ndcg=0.0769 |
| 2026-12-23 | 5d53514 | smoke.jsonl | heuristic | Fresh shadow evaluation with fail-closed verified evidence gate | 0.1333 | 0.0784 | 0.0000 | 1.0000 | retrieval_recall=0.0 (13 claims); candidate_recall=0.1538; candidate_mrr=0.1538; candidate_ndcg=0.1538 |
| 2026-12-23 | 5d53514 | smoke.jsonl | heuristic | Direction-aware evidence shadow evaluation | 0.1333 | 0.0784 | 0.0000 | 1.0000 | retrieval_recall=0.0 (13 claims); candidate_recall=0.1538; candidate_mrr=0.1538; candidate_ndcg=0.1538 |
| 2026-12-28 | efcbca8 | smoke.jsonl | heuristic | Independent OpenAlex smoke after fail-closed verification and authenticated provider access; dense retrieval disabled for deterministic baseline | 0.1333 | 0.0784 | 0.0000 | 1.0000 | retrieval_recall=0.0 (13 claims); candidate_recall=0.0769; candidate_mrr=0.0769; candidate_ndcg=0.0769 |
