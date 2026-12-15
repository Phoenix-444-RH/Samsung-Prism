# Component choices
| Component | Alternatives | Prototype choice / rationale | Evidence or gap |
|---|---|---|---|
| API | Flask, FastAPI | FastAPI with Pydantic for typed requests and OpenAPI | API tests |
| Persistence | SQLite, Postgres | SQLite WAL, no service dependency | replay, erasure tests |
| Evidence grouping | per window, per episode | episode to avoid pseudo-replication | exact 120-window test |
| Belief update | last-write, weighted posterior | beta posterior and three-way marginal likelihood | exact vectors and simulation; offline comparison |
| Retrieval | BM25, dense, hybrid | BM25 + TF-IDF + temporal/context fusion | measured offline; BGE and cross encoder NOT RUN |
| Agent | deterministic, LangGraph | deterministic core because dependency absent; target LangGraph | integration replay; not full agentic implementation |
| LLM | hosted, local | OpenAI-compatible local endpoint, real calls only | unavailable; extraction quarantined |
| Dashboard | Streamlit, HTTP | FastAPI-hosted vanilla UI; optional Streamlit client | API demo test; browser/Streamlit not certified |
| Authorization | infer from memories, explicit boundary | never authorize from memory, user-authored policy separately | security tests |
| Evaluation | vendor scores, same-input evaluation | frozen synthetic independent generator, shared rule | results JSON; public benchmarks NOT RUN |
