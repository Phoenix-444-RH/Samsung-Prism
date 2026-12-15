# Decisions
- Build in this new local folder, no remote push. Python 3.13 compatibility here; target 3.12 remains supported in packaging but untested.
- DNS failure prevents installation of optional packages and downloads. Use installed SQLite, scikit-learn and deterministic Python core. TF-IDF is a lexical fallback, not the requested BGE dense model. Native LangGraph, Qdrant and Streamlit cannot be certified here. No mock LLM benchmark.
- Only local, synthetic data in this run. Explicit structured user facts can bypass LLM extraction; free-text extraction requires a real endpoint.
- Pre-registered offline protocol uses a shared deterministic answer rule (no mock LLM), BM25, BM25 + lexical TF-IDF, last-write and PRISM. It is not full Tier A; no dev tuning. Main test metric is the 96 current-state subset, not all 300 questions. Synthetic templating and small corpora limit external validity.
- Deterministic tests use seeded simulation instead of Hypothesis because package installation was blocked. Streamlit code is supplied but not tested; API-served HTML dashboard is the usable fallback. Qdrant outbox rows are persisted but no vector consumer is implemented.
- Erasure conservatively removes whole supporting source events; related facts sharing those events may also disappear. Historical reads respect current approval, and erased event IDs cannot be replayed under a different key. No claim of physical secure erase across filesystem backups.
- Literature is official abstract-level verification, not full-paper novelty review. No vendor scores used.

- Render demo: use one Python worker, bounded numerical threads, and a generated secret token. Recreate synthetic memory on process startup because the free instance has no persistent disk. Do not change the frozen research configuration or results. Render health checks recover unhealthy instances; an external monitor can keep the service warm but cannot prevent quota exhaustion or maintenance.
