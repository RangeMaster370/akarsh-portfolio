# Results report (1 Dec 2026)

| Split | Questions | Hybrid hit@3 | Vector hit@3 | BM25 hit@3 | Correct citation | Expected fact | Correct refusals | False refusals | Median latency |
|---|---|---|---|---|---|---|---|---|---|
| Development | 47 + 7 | 93.6 % | 93.6 % | 83.0 % | 57.4 % | 59.6 % | 7 / 7 | 21.3 % | 0.56 s |
| Held-out | 64 + 13 | 96.9 % | 95.3 % | 89.1 % | 70.3 % | 64.1 % | 13 / 13 | 21.9 % | 0.99 s |

Held-out failure analysis: the gold article was in the context for 63 of 64 answerable questions; 19 answers lacked the correct citation, 14 of them refusals. The limiting step is the 3B chat model, not retrieval.
