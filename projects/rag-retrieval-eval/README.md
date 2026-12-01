# Retrieval evaluation for document question answering (no LLM)

A small, fully reproducible evaluation of the retrieval step in a retrieval-augmented generation (RAG) system: how often does the right passage come back, and why not when it does not. Built October 2026 as a practice project. **Retrieval only: no language model, no generation, no embeddings.** The documents and questions are **synthetic**: 40 invented fund-policy documents and 840 labelled questions written from templates. No real fund documents are used.

## What it does
- Chunks documents by 1 or 3 sentences; every retrieved chunk carries document id and sentence range, so each answer is traceable to a source passage.
- Three retrievers in NumPy: TF-IDF cosine, BM25, and BM25 with a small hand-written synonym expansion.
- Metrics: MRR and recall at 1, 3 and 5; split by question type (direct wording, paraphrased, held-out paraphrase).
- Error analysis of every recall@3 failure with cited examples (`results/REPORT.md`).

## Results (from `results/summary.json`)
- With 1-sentence chunks, BM25 recall@3 is 0.78 against 0.76 for TF-IDF; recall@1 is 0.56 against 0.51.
- Synonym expansion raises recall@3 on the paraphrases it was written for from 0.71 to 1.00, but **not on held-out paraphrases written afterwards** (0.71 against 0.71). The gain on the designed set is therefore tuning to the test wording, not general ability.
- 3-sentence chunks reach recall@3 of about 1.0 only because each document has just three chunks, so the right document is nearly always in the top three. Compare recall@1 or MRR instead: BM25 0.70 recall@1 with 3-sentence chunks.
- Every remaining failure is "right document, wrong sentence": the retriever finds the right fund but returns another policy sentence from it, probably because fund names dominate the matching terms (not tested).

## Not done
No embeddings or dense retrieval, no reranker, no LLM answer generation or answer-quality scoring, no real documents, no hybrid search, no latency or cost measurement.

## Run
```
pip install -r requirements.txt
python3 -m pytest -q tests
python3 src/run_all.py
```
