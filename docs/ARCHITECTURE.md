# PRISM Memory architecture

```mermaid
flowchart LR
  W1[Provisional Worklet 1 JSON or Protobuf] --> A[Scope and consent gate]
  U[Authenticated user] --> A
  A --> N[Normalize observation]
  N --> E[Episode grouping]
  E --> L[Evidence ledger / SQLite WAL]
  L --> B[Bayesian beliefs and lifecycle]
  B --> R[Scoped keyword + lexical vector retrieval]
  R --> C[FastAPI context response]
  C --> D[Mock downstream consumer]
  U --> F[Feedback and approval]
  F --> L
  C --> X[No authorization from memory]
```

```mermaid
flowchart LR
  A[Consent] --> B[Normalize] --> C[Episode] --> D[Extract structured claims or real LLM text]
  D --> E[Validate source and quotes] --> F[Resolve predicate] --> G[Compare hypotheses] --> H[Decide status] --> I[Commit transaction] --> J[Audit]
```

```mermaid
flowchart TD
  Q[Authenticated query] --> S[User scope sensitivity approval validity]
  S --> F[FTS5 BM25]
  S --> V[TF-IDF lexical fallback]
  S --> T[Temporal and context channels]
  F --> W[Weighted RRF]
  V --> W
  T --> W
  W --> E[Evidence resolution]
  E --> C[Context and exceptions]
```

The code uses a deterministic Python write orchestration, SQLite projections, and authorized in-memory FTS5/TF-IDF ranking. LangGraph, local Qdrant and neural reranking are target architecture, not certified components. The outbox is persisted, but a vector consumer is not implemented. Episode rebuild is intentionally simple and inefficient for large histories. The graph is represented by evidence and context references, not a full graph query engine.
