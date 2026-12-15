# Viva Q&A
1. What is Worklet 2? Persona memory, retrieval and inference.
2. Why memory? Context persists beyond one session.
3. What is RAG? Retrieve relevant evidence for generation; the offline rule is a diagnostic, not an LLM generator.
4. Why episode grouping? Correlated windows are not independent observations.
5. What is a beta prior? A two-parameter model for binary evidence with a uniform initial prior here.
6. What is confidence? Posterior mean from weighted evidence, not LLM judgment.
7. Why quality weights? Missing or weak signals should not have the same influence as stronger ones.
8. What does stable mean? A single outcome distribution explains observations.
9. What does changed mean? Two time segments are better supported.
10. What does conditional mean? Outcomes depend on observed context.
11. What is confounding? Context and time coincide, so we cannot identify which caused change.
12. Why ask users? Avoid overconfident resolution of underdetermined conflicts.
13. Can memory authorize actions? No; the response explicitly disclaims authorization.
14. How is scope enforced? User, scope and sensitivity filters run before search.
15. What is FTS5? SQLite full-text index with BM25 ranking.
16. Why hybrid? Complementary rankings may improve retrieval; current implementation is lexical fallback.
17. What is RRF? Weighted reciprocal rank fusion.
18. How is feedback applied? Authenticated correction adds high-reliability evidence and retracts the old belief.
19. How is erasure handled? Delete source event content and rebuild derived tables/indexes; replay tombstones block erased event IDs.
20. What is new? Candidate combination, not established novelty; full-text audit required.
21. Is your dataset real? No, seeded synthetic personas; independent real-world evaluation needed.
22. What is the primary metric? Current-state accuracy; measured offline and reported in EVALUATION.md.
23. Did you reproduce Mem0 and A-MEM? No, model and dependency access unavailable; NOT RUN.
24. Where does it fail? Context ambiguity, limited recall, templated diagnostic, no verified neural retrieval or official handoff.
25. What is next? Acquire real data/assigned models; validate dependencies, freeze config and run full reproducible experiments.
