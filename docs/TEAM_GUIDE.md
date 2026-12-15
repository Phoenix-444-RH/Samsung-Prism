# Four-member team guide
| Member | Ownership | Reading order |
|---|---|---|
| 1 | Baselines, Mem0 | baseline READMEs, EVALUATION, runner; reproduce with real endpoint |
| 2 | Benchmark framework and A-MEM | DATA_CARD, dataset.py, runner.py, official evaluator contracts |
| 3 | Memory and retrieval | models.py, episodes.py, math.py, engine.py, store.py, search.py |
| 4 | Inference and API | API, access.py, inference, demo.py, tests and integration contracts |
Everyone should understand the novelty limitations and independently run tests. Two members should label judge outputs once actual judge runs are available. The team, not the code, must obtain actual Worklet 1 samples and assigned baseline list.
