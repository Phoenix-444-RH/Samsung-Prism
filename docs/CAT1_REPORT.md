# CAT-1 report — PRISM Memory (draft)
## Problem
The Trust-Aware Personal Digital Twin needs a memory layer that can interpret changing personal preferences while preserving evidence and permission boundaries. Worklet 2 provides persona memory and inference, not autonomous action decisions.
## Approach
An authenticated ingestion API receives provisional observations or explicit user statements. It groups related 30-second windows into episodes, assigns reliability weights, computes beta-posterior confidence and compares stable, changed and context-conditioned hypotheses. Only scoped, approved memory is exposed by default. Correction and erasure are tested.
## Candidate novelty
See NOVELTY.md. The combination is a candidate, not an established priority claim.
## Evaluation
The measured protocol and all values are generated in EVALUATION.md from committed result files. Offline diagnostics use lexical retrieval and a shared deterministic answer rule. They are not the intended full RAG/agentic AI comparison; no vendor scores are copied. Real model and public benchmark runs remain blocked.
## Limitations and next steps
Obtain Worklet 1 samples and assigned baselines, install model dependencies, validate the full agentic/RAG pipeline, tune on dev and freeze a new config, run all baselines and public benchmarks, add independent human scenarios, and record demo videos. The draft is not final submission material until these are addressed.
