# Method

## Corpus
40 invented funds with deliberately similar names (for example Northwind and Northgate), seven policy sentences each (fee, benchmark, rebalancing, issuer limit, exclusion, dealing day, minimum investment) in random order. Each fact yields three questions: direct wording, a paraphrase, and a held-out paraphrase. The gold label is the document and sentence index.

## Retrievers
Lower-cased word tokens with a short stop-word list. TF-IDF uses smoothed inverse document frequency and cosine similarity. BM25 uses k1 = 1.5 and b = 0.75. The expansion adds a few hand-written synonyms to the query (for example charge to fee). The map was written while looking at the paraphrase templates and frozen before the held-out questions were written.

## Scoring
A hit needs the correct document and a chunk whose sentence range contains the gold sentence. Reported: MRR, recall at 1, 3 and 5, and recall at 3 by question type. Failures at k = 3 are labelled "wrong fund" or "right fund, wrong sentence".

## Limits
- Templated text is far easier than real documents: clean sentences, one fact per sentence, no tables, no numbers to confuse.
- The synonym result shows tuning to a test set; only the held-out column is evidence of generalisation, and there it is flat.
- With few chunks per document, recall at 3 saturates. Use MRR and recall at 1.
- No statistical intervals were computed; with 280 questions per type, differences of a few points are within noise.

## Next steps
Dense embeddings and a hybrid retriever, a reranker, real public fund documents, answer-faithfulness checks on generated text, and confidence intervals.
