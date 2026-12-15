# Decisions
- Build in this new local folder, no remote push. Python 3.13 compatibility here; target 3.12 remains supported in packaging but untested.
- DNS failure prevents installation of optional packages and downloads. Use installed SQLite, scikit-learn and deterministic Python core. TF-IDF is a lexical fallback, not the requested BGE dense model. Native LangGraph, Qdrant and Streamlit cannot be certified here. No mock LLM benchmark.
- Only local, synthetic data in this run. Explicit structured user facts can bypass LLM extraction; free-text extraction requires a real endpoint.
