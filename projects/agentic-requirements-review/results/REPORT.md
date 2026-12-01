# Results

Data: 969 real requirements from the public PROMISE_exp set (CC BY-SA 3.0). Test cases for trace recovery are synthetic (190, generated from requirements of projects 8, 3 and 46; 58 requirements deliberately left without a test). No LLM was called: none: offline mode (rules + trained classifier). Hosted-LLM checker is implemented and unit-tested with a fake model only.

Vector store: pgvector (HNSW, cosine).

## Classifier agent (held-out 25 %)

- 12-class accuracy 0.773, macro F1 0.604; functional vs non-functional accuracy 0.888.
- Confidence below 0.5 on 55.0% of requirements; accuracy 0.945 above and 0.632 below that threshold. This is why low-confidence findings go to a human.

## Quality checks: injected defects in real requirements

| defect | injected | detected | rate | flag rate on unmodified requirements |
|---|---|---|---|---|
| vague_term | 231 | 174 | 0.753 | 0.045 |
| escape_clause | 239 | 239 | 1.000 | 0.012 |
| not_singular | 215 | 186 | 0.865 | 0.112 |
| no_modal | 188 | 188 | 1.000 | 0.045 |
| not_measurable | 26 | 15 | 0.577 | 0.017 |

The flag rate on unmodified requirements is not a false-positive rate: real requirements do contain vague terms and missing values. It shows how much reviewer attention the check asks for.

## Trace recovery (test case to requirement)

| split | method | tests | recall@1 | recall@3 | MRR |
|---|---|---|---|---|---|
| tune_project_8 | bm25 | 73 | 0.973 | 1.000 | 0.982 |
| tune_project_8 | dense_pgvector | 73 | 0.959 | 0.973 | 0.968 |
| tune_project_8 | hybrid_rrf | 73 | 0.973 | 0.973 | 0.979 |
| tune_project_8 | hybrid_rrf_rerank | 73 | 0.973 | 1.000 | 0.982 |
| heldout_projects_3_46 | bm25 | 117 | 0.940 | 0.957 | 0.954 |
| heldout_projects_3_46 | dense_pgvector | 117 | 0.829 | 0.940 | 0.887 |
| heldout_projects_3_46 | hybrid_rrf | 117 | 0.949 | 0.957 | 0.957 |
| heldout_projects_3_46 | hybrid_rrf_rerank | 117 | 0.949 | 0.957 | 0.957 |

The reranker was trained on project 8 only; projects 3 and 46 are held out.

## pgvector HNSW vs exact search

- 190 queries: top-1 agreement 1.000, mean top-5 overlap 1.000.

## Guardrails (fault injection)

- 52 of 52 valid findings kept; 40 of 40 corrupted findings rejected ({'empty_evidence': 6, 'bad_label': 6, 'fake_id': 8, 'bad_confidence': 6, 'fake_evidence': 14}).

## Whole graph on held-out projects 3 and 46

- 156 requirements, 117 tests, 0.367 s (2.35 ms per requirement).
- Report: {'requirements': 156, 'findings_by_smell': {'vague_term': 2, 'not_singular': 4, 'not_measurable': 3, 'escape_clause': 5}, 'coverage_gaps': 44, 'rejected_by_guardrails': 0, 'escalated_to_human': 3}
- Coverage gaps: 38 of 39 real gaps found; 44 flagged (precision 0.864, recall 0.974).

## Human in the loop

- Input: 8 real performance/availability requirements with their numbers removed. Run paused for review: True; 2 items shown; reviewer rejected 1; rejected items removed from the result: True; final findings 3; resumed from checkpoint: True.

## MCP server

- Tools: check_requirement, classify_requirement, trace_test. Demo call results are in summary.json.
