# EU AI Act and GDPR question answering, with a measured RAG pipeline

A retrieval-augmented assistant that answers questions about the GDPR (Regulation 2016/679) and the EU AI Act (Regulation 2024/1689) from the official EUR-Lex texts, cites the article it relies on, and refuses questions the two laws do not answer. It runs locally with Ollama, so no data leaves the machine.

Most of the work went into the evaluation: 131 test questions, a development and a held-out split fixed before the first model call, a prompt frozen by hash before the held-out run, and every metric written to `results/`.

## Results on the held-out set (77 questions, run 1 December 2026)

| Measure | Result |
|---|---|
| Correct article in the top 3 search results, hybrid search | 96.9 % (62 of 64) |
| Same, vector search alone / BM25 alone | 95.3 % / 89.1 % |
| Answer cites the correct article | 70.3 % (45 of 64) |
| Answer contains the expected fact (e.g. "72 hours") | 64.1 % |
| Questions outside both laws correctly refused | 100 % (13 of 13) |
| Answerable questions wrongly refused | 21.9 % (14 of 64) |
| Median answer time / 90th percentile | 0.99 s / 1.65 s |
| Tokens per question (prompt / answer) | 1,351 / 62 |

Chat model `qwen2.5:3b`, embedding model `nomic-embed-text`, five chunks of context, on an Apple-silicon Mac.

Where it fails: the correct article was in the model's context for 63 of 64 answerable questions. Of the 19 questions without a correct citation, 14 were refusals, so the weak point is the cautious 3-billion-parameter model and not the search. A larger model is the next comparison (see `docs/METHOD.md`).

## Run it

```
ollama pull qwen2.5:3b && ollama pull nomic-embed-text
python3 -m unittest discover -s tests     # 11 tests, incl. 3 deliberate-fault tests
python3 run_all.py fetch                  # official texts, SHA-256 provenance, article check
python3 run_all.py run --split dev
python3 run_all.py run --split heldout
```

Standard library only (Python 3.9+). On macOS, `Run project.command` does all of this.

## Layout

- `src/rag/corpus.py` parses the EUR-Lex HTML into 99 + 113 articles and 491 chunks that keep their article number.
- `src/rag/retrieve.py` BM25, cosine similarity and reciprocal-rank fusion.
- `src/rag/llm.py` the Ollama client, the answer prompt and the citation parser.
- `src/rag/evaluate.py` metrics and plots.
- `data/questions.json` 111 answerable questions with the article and an expected fact, and 20 out-of-scope questions.
- `results/<split>/` `summary.json`, `answers.jsonl`, plots and a SHA-256 manifest.

Not legal advice. Built by Akarsh Hareendran Nair, December 2026.
