# Agentic requirements review

A multi-agent system in LangGraph that reviews software requirements. It sorts each requirement into a category, checks it for quality defects, links test cases to requirements and lists coverage gaps. Findings it is unsure about go to a person. The checks are also available as an MCP server.

I built it in November 2026 as a portfolio project. The requirements are real: 969 requirements from 49 projects in the public PROMISE_exp data set. The test cases are synthetic. I generated them from the requirements because the data set has none. No LLM was called for any number below; the agents ran offline with rules and a trained classifier. There is also a checker for a hosted LLM, but I have only tested it with a fake model.

## What it does

```
START ──► classify ──► quality ──┐
  └─────► trace ─────────────────┴─► review (guardrails, human in the loop) ──► report
```

| Agent | Method | Output |
|---|---|---|
| classify | TF-IDF + logistic regression, 12 PROMISE categories | category and confidence per requirement |
| quality | explainable rules (INCOSE / ISO 29148 / EARS guidance) using the category | findings: vague term, escape clause, several requirements in one, missing modal verb, performance-type requirement without a value |
| trace | hybrid retrieval: BM25 + dense vectors in **pgvector** (HNSW, cosine), fused with RRF, then a learned reranker | top-3 requirements per test case |
| review | guardrails (schema, label allow-list, cited ID exists, quoted evidence exists), coverage gaps, escalation; `interrupt()` for human review | validated findings, gaps, escalations |
| report | counts | review summary |

## Results (from `results/summary.json`)

| Check | Result |
|---|---|
| Classifier, held-out 25 % (242 requirements) | accuracy 0.77 (12 classes), functional vs non-functional 0.89, macro F1 0.60 |
| Classifier confidence as escalation signal | accuracy 0.94 at confidence ≥ 0.5 vs 0.63 below |
| Injected defects detected in real requirements | escape clause 1.00, missing modal 1.00, several in one 0.87, vague term 0.75, missing value 0.58 |
| Trace recovery recall@1, held-out projects 3 and 46 (117 tests) | BM25 0.94, dense 0.83, hybrid 0.95, hybrid + rerank 0.95 |
| Coverage gaps, held-out projects | 38 of 39 found, precision 0.86 |
| Guardrails, fault injection | 40 of 40 corrupted findings rejected, 52 of 52 valid kept |
| pgvector HNSW vs exact search | top-1 agreement 1.00 on 190 queries |
| Whole graph | 2.35 ms per requirement (offline mode, one CPU) |

Notes on the results:
- BM25 alone does well here because the synthetic tests reuse the requirements' vocabulary. Dense vectors are weaker (the embeddings are local LSA, not a neural model). Hybrid fusion matches BM25 or beats it by a little; the reranker trained on project 8 adds nothing on the held-out projects. With real, differently worded tests I expect the dense and reranking steps to matter more; that is the next experiment.
- Missing values are the hardest defect to find. The check depends on the classifier recognising a performance or availability requirement once its number is gone, and the classifier is weakest on small classes (F1 by class in `results/summary.json`).
- Classifier confidence works as a signal for when to ask a person: accuracy falls from 0.94 to 0.63 below a confidence of 0.5, so those findings go to a person.

## Run it

```bash
pip install -r requirements.txt
python -m pytest -q                      # 20 tests; the pgvector test runs when ARR_DATABASE_URL is set
python src/run_all.py                    # exact in-memory vector store
ARR_DATABASE_URL="postgresql://user@localhost/arr" python src/run_all.py   # PostgreSQL + pgvector
python -m arr.mcp_server                 # MCP server over stdio (run from src/)
```

PostgreSQL needs the `vector` extension (pgvector ≥ 0.5 for HNSW). The CI file (`.github/workflows/ci.yml`) runs the tests against the `pgvector/pgvector` image; it has been written but not yet run on GitHub.

## Limits

- Test cases are synthetic rewordings of the requirements; trace recovery on real test suites will be harder.
- Defect detection is measured on defects injected into real requirements, so the detection rates are recall on known defects. The flag rate on unmodified requirements is reported separately and is not a false-positive rate.
- No neural embedding model and no hosted LLM were used in the reported runs (the build environment could not download models or call APIs). Both can be plugged into the same interfaces.
- This is a review assistant for engineers. It does not replace qualified review in a DO-178C or ISO 26262 process.

## Data licence

`data/PROMISE_exp.arff` is the PROMISE_exp data set (Lima et al., 2019, extending tera-PROMISE NFR by Cleland-Huang et al.), distributed under CC BY-SA 3.0. See `data/README.md`.
