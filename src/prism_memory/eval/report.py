"""Report generator: results only, no paper or invented scores."""
from pathlib import Path
import json
ROOT=Path(__file__).resolve().parents[3]
def generate():
    runs=[]
    for p in sorted((ROOT/'results').glob('*-offline-*.json')):
        runs.append((p,json.loads(p.read_text(encoding='utf-8'))))
    out=['# PRISM Memory — measured evaluation','', 'Offline diagnostic only. This is not a completed CAT-1 Tier A comparison. No external memory system or trained embedding model was reproduced in this environment. Synthetic data cannot establish real-world performance.','']
    for p,d in runs:
        out.extend([f'## {d["run_id"]}',f'File: `results/{p.name}`; commit `{d["git_commit"]}`; dataset SHA-256 `{d["dataset_hash"]}`; config SHA-256 `{d["config_hash"]}`.',f'Answerer: {d["models"]["answerer"]}. Embedder: {d["models"]["embedder"]}.','', '| System | Current accuracy | All accuracy | P@5 | Fixed P@5 | Max fixed P@5 | Recall@5 | F1 | MRR | Mean returned | p95 ms (small corpus) |','|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|'])
        for s,m in d['metrics'].items():
            out.append(f'| {s} | {m["current_accuracy"]:.2%} | {m["accuracy"]:.2%} | {m["precision_at_5"]:.2%} | {m["fixed_precision_at_5"]:.2%} | {m["max_fixed_precision"]:.2%} | {m["recall_at_5"]:.2%} | {m["f1"]:.2%} | {m["mrr"]:.3f} | {m["returned_mean"]:.2f} | {m["query_p95_ms"]:.2f} |')
        c=d['comparison'];m=d['metrics']['prism'];out.extend(['',f'Comparison: {c["wording"]} **within this offline protocol**. Best comparator: {c["best_baseline"]}. Absolute gain {c["gain_percentage_points"]:+.2f} pp; relative gain {c["relative_gain_percent"]:+.2f}%; persona-cluster bootstrap 95% CI [{c["ci95_percentage_points"][0]:+.2f}, {c["ci95_percentage_points"][1]:+.2f}] pp; paired exact McNemar p={c["mcnemar_p"]:.5f}. Current-state denominator: {m["current_questions"]}, all-question denominator: {m["questions"]}.','', '| PRISM goal | Measured | Status |','|---|---:|---|'])
        for name,key,threshold in [('P@5','precision_at_5',.9),('Recall@5','recall_at_5',.85),('F1','f1',.85),('MRR','mrr',.85)]:out.append(f'| {name} ≥ {threshold:.0%} | {m[key]:.2%} | {"MET" if m[key]>=threshold else "MISSED"} |')
        out.extend(['| p95 ≤ 500 ms at 10,000 memories | NOT RUN | NOT CERTIFIED |','| Calibration / extraction / update / temporal / inference targets | NOT RUN | NOT CERTIFIED |','| Full memory-reference validity | NOT RUN | nonempty evidence IDs are not proof of validity |','', 'Other requested runs: '+ '; '.join(f'{k}: NOT RUN ({v})' for k,v in d['not_run'].items())+'.',''])
        if d['split']=='test':
            errors=[x for x in d['rows'] if x['system']=='prism' and not x['correct']][:20];out.extend(['### First 20 recorded PRISM errors (not manually adjudicated)','| Question | Type | Expected | Returned | Retrieved count |','|---|---|---|---|---:|'])
            for x in errors:out.append(f'| {x["question_id"]} | {x["type"]} | {str(x["expected"]).replace("|","/")} | {str(x["answer"]).replace("|","/")} | {x["returned"]} |')
            out.extend(['','Possible causes include unpromoted candidates, context insufficiency and limited retrieval; these are hypotheses, not manually confirmed causal diagnoses.'])
    out.extend(['','## Interpretation','- The baseline called hybrid is BM25 + lexical TF-IDF, not BGE + neural reranker. The same deterministic closed-option answer rule is applied to each offline system. It is not a mock LLM and no LLM benchmark result is asserted.','- Reference IDs, source spans and API authorization are covered by separate tests; the benchmark `reference_nonempty` is only a structural check.','- The primary current-state subset has fewer questions than the whole test. At 300 total questions, one answer = 0.33 percentage points; at 96 current-state questions one answer = 1.04 points.','- No dev tuning was performed. The offline configuration was committed before test evaluation.','- The dataset is synthetic with templated predicates and options; retrieval and answer rule may benefit from these regularities. Independent human scenarios, public benchmarks and real Worklet 1 signals are essential before research claims.'])
    p=ROOT/'docs/EVALUATION.md';p.write_text('\n'.join(out)+'\n',encoding='utf-8');return p
