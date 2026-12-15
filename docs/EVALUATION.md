# PRISM Memory — measured evaluation

Offline diagnostic only. This is not a completed CAT-1 Tier A comparison. No external memory system or trained embedding model was reproduced in this environment. Synthetic data cannot establish real-world performance.

## dev-offline-6a95b4789a
File: `results/dev-offline-6a95b4789a.json`; commit `ef3a36eefe3459c92eaf4c676bc172dd72d2cce1`; dataset SHA-256 `0007d6970bb3b02d1905136fb66117c428d3ef42cbc9c626fef730b4ec762eaf`; config SHA-256 `b53f4e7dc7380fc29b3e79482a710b6821644817936593cca99eef5cefaa9d82`.
Answerer: deterministic shared closed-option rule; no LLM. Embedder: TF-IDF lexical fallback.

| System | Current accuracy | All accuracy | P@5 | Fixed P@5 | Max fixed P@5 | Recall@5 | F1 | MRR | Mean returned | p95 ms (small corpus) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| bm25 | 58.33% | 38.67% | 30.00% | 20.00% | 50.00% | 70.00% | 42.00% | 1.000 | 4.32 | 4.81 |
| hybrid | 66.67% | 42.67% | 35.00% | 25.00% | 50.00% | 75.00% | 47.73% | 1.000 | 4.32 | 23.89 |
| last_write | 70.83% | 42.67% | 83.89% | 50.00% | 50.00% | 100.00% | 91.24% | 0.979 | 2.84 | 5.02 |
| prism | 83.33% | 57.33% | 70.83% | 19.72% | 50.00% | 48.61% | 57.66% | 0.736 | 1.00 | 33.70 |

Comparison: meets the numeric 0.2 threshold, not statistically established **within this offline protocol**. Best comparator: last_write. Absolute gain +12.50 pp; relative gain +17.65%; persona-cluster bootstrap 95% CI [+0.00, +25.00] pp; paired exact McNemar p=0.50781. Current-state denominator: 24, all-question denominator: 75.

| PRISM goal | Measured | Status |
|---|---:|---|
| P@5 ≥ 90% | 70.83% | MISSED |
| Recall@5 ≥ 85% | 48.61% | MISSED |
| F1 ≥ 85% | 57.66% | MISSED |
| MRR ≥ 85% | 73.61% | MISSED |
| p95 ≤ 500 ms at 10,000 memories | NOT RUN | NOT CERTIFIED |
| Calibration / extraction / update / temporal / inference targets | NOT RUN | NOT CERTIFIED |
| Full memory-reference validity | NOT RUN | nonempty evidence IDs are not proof of validity |

Other requested runs: Mem0: NOT RUN (dependencies/model endpoint unavailable or not reproduced); A-MEM: NOT RUN (dependencies/model endpoint unavailable or not reproduced); LongMemEval: NOT RUN (dataset and official evaluator not available); LoCoMo: NOT RUN (dataset not available); ablations: NOT RUN (not implemented in this revision).

## test-offline-ce798b8733
File: `results/test-offline-ce798b8733.json`; commit `138c892d2f0a8a4e1ff72036f27a0e9f2835f589`; dataset SHA-256 `318075b2a607d9ed49ebc36705144139fdc13831cc9cbdad7c8dcdfc4acab641`; config SHA-256 `b53f4e7dc7380fc29b3e79482a710b6821644817936593cca99eef5cefaa9d82`.
Answerer: deterministic shared closed-option rule; no LLM. Embedder: TF-IDF lexical fallback.

| System | Current accuracy | All accuracy | P@5 | Fixed P@5 | Max fixed P@5 | Recall@5 | F1 | MRR | Mean returned | p95 ms (small corpus) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| bm25 | 67.71% | 40.00% | 30.00% | 20.00% | 50.00% | 70.00% | 42.00% | 1.000 | 4.32 | 5.09 |
| hybrid | 71.88% | 42.33% | 35.62% | 25.63% | 50.00% | 75.62% | 48.43% | 1.000 | 4.32 | 15.37 |
| last_write | 67.71% | 37.67% | 83.98% | 50.00% | 50.00% | 100.00% | 91.29% | 0.977 | 2.84 | 6.03 |
| prism | 89.58% | 66.33% | 73.15% | 24.72% | 50.00% | 53.61% | 61.87% | 0.736 | 1.24 | 20.98 |

Comparison: improves **within this offline protocol**. Best comparator: hybrid. Absolute gain +17.71 pp; relative gain +24.64%; persona-cluster bootstrap 95% CI [+14.58, +20.83] pp; paired exact McNemar p=0.00232. Current-state denominator: 96, all-question denominator: 300.

| PRISM goal | Measured | Status |
|---|---:|---|
| P@5 ≥ 90% | 73.15% | MISSED |
| Recall@5 ≥ 85% | 53.61% | MISSED |
| F1 ≥ 85% | 61.87% | MISSED |
| MRR ≥ 85% | 73.61% | MISSED |
| p95 ≤ 500 ms at 10,000 memories | NOT RUN | NOT CERTIFIED |
| Calibration / extraction / update / temporal / inference targets | NOT RUN | NOT CERTIFIED |
| Full memory-reference validity | NOT RUN | nonempty evidence IDs are not proof of validity |

Other requested runs: Mem0: NOT RUN (dependencies/model endpoint unavailable or not reproduced); A-MEM: NOT RUN (dependencies/model endpoint unavailable or not reproduced); LongMemEval: NOT RUN (dataset and official evaluator not available); LoCoMo: NOT RUN (dataset not available); ablations: NOT RUN (not implemented in this revision).

### First 20 recorded PRISM errors (not manually adjudicated)
| Question | Type | Expected | Returned | Retrieved count |
|---|---|---|---|---:|
| test-00-current-1 | current | no | not enough information | 0 |
| test-00-past-2 | past | not enough information | no | 1 |
| test-00-bundle-0 | bundle | no / no / not enough information / yes / not enough information | no / not enough information / not enough information / yes / not enough information | 2 |
| test-00-bundle-1 | bundle | no / not enough information / yes / not enough information / no | not enough information / not enough information / yes / not enough information / no | 2 |
| test-00-bundle-2 | bundle | not enough information / yes / not enough information / no / no | not enough information / yes / not enough information / no / not enough information | 2 |
| test-00-bundle-3 | bundle | yes / not enough information / no / no / not enough information | yes / not enough information / no / not enough information / not enough information | 2 |
| test-00-bundle-4 | bundle | not enough information / no / no / not enough information / yes | not enough information / no / not enough information / not enough information / yes | 2 |
| test-00-bundle-5 | bundle | no / no / not enough information / yes / not enough information | no / not enough information / not enough information / yes / not enough information | 2 |
| test-00-bundle-6 | bundle | no / not enough information / yes / not enough information / no | not enough information / not enough information / yes / not enough information / no | 2 |
| test-00-bundle-7 | bundle | not enough information / yes / not enough information / no / no | not enough information / yes / not enough information / no / not enough information | 2 |
| test-00-bundle-8 | bundle | yes / not enough information / no / no / not enough information | yes / not enough information / no / not enough information / not enough information | 2 |
| test-01-current-0 | current | no | not enough information | 0 |
| test-01-past-2 | past | yes | not enough information | 0 |
| test-01-bundle-0 | bundle | no / not enough information / yes / not enough information / yes | not enough information / not enough information / yes / not enough information / yes | 2 |
| test-01-bundle-1 | bundle | not enough information / yes / not enough information / yes / no | not enough information / yes / not enough information / yes / not enough information | 2 |
| test-01-bundle-2 | bundle | yes / not enough information / yes / no / not enough information | yes / not enough information / yes / not enough information / not enough information | 2 |
| test-01-bundle-3 | bundle | not enough information / yes / no / not enough information / yes | not enough information / yes / not enough information / not enough information / yes | 2 |
| test-01-bundle-4 | bundle | yes / no / not enough information / yes / not enough information | yes / not enough information / not enough information / yes / not enough information | 2 |
| test-01-bundle-5 | bundle | no / not enough information / yes / not enough information / yes | not enough information / not enough information / yes / not enough information / yes | 2 |
| test-01-bundle-6 | bundle | not enough information / yes / not enough information / yes / no | not enough information / yes / not enough information / yes / not enough information | 2 |

Possible causes include unpromoted candidates, context insufficiency and limited retrieval; these are hypotheses, not manually confirmed causal diagnoses.

## Interpretation
- The baseline called hybrid is BM25 + lexical TF-IDF, not BGE + neural reranker. The same deterministic closed-option answer rule is applied to each offline system. It is not a mock LLM and no LLM benchmark result is asserted.
- Reference IDs, source spans and API authorization are covered by separate tests; the benchmark `reference_nonempty` is only a structural check.
- The primary current-state subset has fewer questions than the whole test. At 300 total questions, one answer = 0.33 percentage points; at 96 current-state questions one answer = 1.04 points.
- No dev tuning was performed. The offline configuration was committed before test evaluation.
- The dataset is synthetic with templated predicates and options; retrieval and answer rule may benefit from these regularities. Independent human scenarios, public benchmarks and real Worklet 1 signals are essential before research claims.
