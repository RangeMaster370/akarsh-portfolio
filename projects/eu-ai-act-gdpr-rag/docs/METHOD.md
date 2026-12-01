# Method

## Data
- GDPR: EUR-Lex HTML of CELEX 32016R0679, saved from the browser on 1 Dec 2026 because EUR-Lex returned an empty bot-check page to the script (809,040 bytes, SHA-256 30203fb8…f019).
- AI Act: CELEX 32024R1689, downloaded on 1 Dec 2026 through the EU Publications Office (cellar) after the EUR-Lex request came back empty (1,262,391 bytes, SHA-256 8f0b6563…721a).
- The parser splits the enacting terms at each "Article n" heading and stops at the closing formula. It found 99 GDPR and 113 AI Act articles, matching the official numbering; the run stops if the counts differ. Recitals and annexes are not included.
- Articles longer than 220 words are split into windows of 220 words with 40 words of overlap; each chunk starts with its law, article number and title. 491 chunks.

## Questions
- 57 GDPR and 54 AI Act questions written by hand, each with its article and one short fact that must appear in a correct answer (e.g. "72 hours" for GDPR Article 33). Before any model call, a check confirmed that every expected fact appears in the official text of its article (111 of 111 passed).
- 20 questions outside both laws (VAT, the Digital Markets Act, sports results) to test refusals.
- Split by a hash of the question id, fixed before the first run: 54 development, 77 held-out.

## Pipeline
- BM25 (k1 1.5, b 0.75) on lower-cased tokens without stop words.
- `nomic-embed-text` embeddings with its search_document / search_query prefixes, cosine similarity.
- Hybrid: reciprocal-rank fusion (k 60) of the two rankings.
- The top five hybrid chunks go to `qwen2.5:3b` (temperature 0, seed 7, 8k context, at most 300 answer tokens) with a system prompt that allows only the given sources, demands a "Sources:" line and the reply NOT IN SOURCES when the answer is missing.

## Metrics
- Retrieval: hit@3 and mean reciprocal rank of the gold article (distinct articles, not chunks).
- Answers: correct citation (gold article among the cited ones), expected fact present (spaces and punctuation ignored), false refusals, correct refusals, latency, prompt and answer tokens from Ollama.
- A failed request is scored as a miss. None failed in the final runs.

## Verification
- 11 unit tests, three of them deliberate-fault tests: a wrong article, a missing fact and an answer to an out-of-scope question must each lower the score.
- The held-out run writes `results/heldout_freeze.json` with the prompt and question-file hashes; a later run with a different prompt is refused unless forced.
- Every result file is listed with its SHA-256 in `results/<split>/manifest.json`.

## What happened during the runs
- The first held-out attempt stopped after 10 of 77 questions when one Ollama request hung; it wrote no results. I added retries, a 300-token answer cap, `keep_alive` and `caffeinate`, then re-ran the development and held-out sets. The prompt and questions were unchanged (same hashes).

## Limits
- One small local model. The cost per query is reported as tokens; there is no cloud bill.
- The expected-fact check is strict string matching, so a correct paraphrase ("twenty million euros") counts as a miss.
- Questions were written by one person and may be easier than real user questions.
- Recitals, annexes and later amendments are not indexed.

## Next steps
- Compare a 7B or larger model on the same frozen prompt and questions.
- Add a reranker and test whether three chunks of context reduce over-cautious refusals.
- Add annexes (e.g. AI Act Annex III) and a second reviewer for the question set.
