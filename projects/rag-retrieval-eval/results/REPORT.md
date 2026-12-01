# Results

40 synthetic fund-policy documents, 840 questions (280 direct, 280 paraphrased, 280 held-out paraphrases). Retrieval only.

| chunk (sentences) | method | MRR | recall@1 | recall@3 | recall@5 | recall@3 direct | recall@3 paraphrase | recall@3 held-out |
|---|---|---|---|---|---|---|---|---|
| 1 | tfidf | 0.653 | 0.514 | 0.761 | 0.911 | 0.896 | 0.696 | 0.689 |
| 1 | bm25 | 0.684 | 0.557 | 0.776 | 0.918 | 0.907 | 0.711 | 0.711 |
| 1 | bm25_expand | 0.822 | 0.749 | 0.873 | 0.958 | 0.907 | 1.000 | 0.711 |
| 3 | tfidf | 0.819 | 0.674 | 0.990 | 1.000 | 1.000 | 0.989 | 0.982 |
| 3 | bm25 | 0.838 | 0.705 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| 3 | bm25_expand | 0.902 | 0.821 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |

## Error analysis (recall@3 failures)

- tfidf_chunk1: 201 failures, by category {'right_fund_wrong_sentence': 200, 'wrong_fund': 1}
- bm25_chunk1: 188 failures, by category {'right_fund_wrong_sentence': 188}
- bm25_expand_chunk1: 107 failures, by category {'right_fund_wrong_sentence': 107}
- tfidf_chunk3: 8 failures, by category {'right_fund_wrong_sentence': 8}
- bm25_chunk3: 0 failures, by category {}
- bm25_expand_chunk3: 0 failures, by category {}

Examples for bm25_expand with 1-sentence chunks:
- [right_fund_wrong_sentence] What is the smallest first deposit accepted by Alderwood Small Cap Fund? | gold DOC000 sentence 3 | top result DOC000 sentences 2-2: No single issuer may exceed 15 percent of the net assets of Alderwood Small Cap Fund.
