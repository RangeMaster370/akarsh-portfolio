"""Hybrid retrieval for trace recovery: BM25 + dense vectors, fused with reciprocal rank fusion (RRF),
then reordered by a small learned reranker (logistic regression over explainable features)."""
from __future__ import annotations

import numpy as np
from sklearn.linear_model import LogisticRegression

from .bm25 import BM25, tokens


def rrf(rankings: list[list[str]], k: int = 60) -> dict[str, float]:
    score: dict[str, float] = {}
    for ranking in rankings:
        for rank, doc in enumerate(ranking, start=1):
            score[doc] = score.get(doc, 0.0) + 1.0 / (k + rank)
    return score


class HybridRetriever:
    def __init__(self, reqs: dict[str, str], projects: dict[str, int], embedder, store):
        self.reqs, self.projects, self.embedder, self.store = reqs, projects, embedder, store
        self.bm25 = {}
        for p in sorted(set(projects.values())):
            self.bm25[p] = BM25({i: t for i, t in reqs.items() if projects[i] == p})
        ids = list(reqs)
        store.upsert(ids, [projects[i] for i in ids], embedder.encode([reqs[i] for i in ids]))
        self.reranker = None

    # --- single retrievers
    def bm25_search(self, q, project, k=50):
        return self.bm25[project].search(q, k)

    def dense_search(self, q, project, k=50):
        return self.store.search(self.embedder.encode([q])[0], k=k, project=project)

    def hybrid_search(self, q, project, k=50):
        b, d = self.bm25_search(q, project, k), self.dense_search(q, project, k)
        fused = rrf([[i for i, _ in b], [i for i, _ in d]])
        return sorted(fused.items(), key=lambda x: -x[1])[:k], dict(b), dict(d)

    # --- reranker
    def _features(self, q, cands, bm, dn):
        qt = set(tokens(q))
        bmax = max(bm.values(), default=1.0) or 1.0
        rows = []
        for rank, (i, s) in enumerate(cands, start=1):
            dt = set(tokens(self.reqs[i]))
            jac = len(qt & dt) / max(1, len(qt | dt))
            rows.append([bm.get(i, 0.0) / bmax, dn.get(i, 0.0), s * 60, jac, 1.0 / rank])
        return np.array(rows)

    def fit_reranker(self, queries: list[tuple[str, int, str]], depth: int = 20):
        X, y = [], []
        for q, project, gold in queries:
            cands, bm, dn = self.hybrid_search(q, project, depth)
            f = self._features(q, cands, bm, dn)
            X += list(f)
            y += [int(i == gold) for i, _ in cands]
        self.reranker = LogisticRegression(max_iter=2000, class_weight="balanced").fit(np.array(X), np.array(y))
        return self

    def search(self, q, project, k=5, depth=20, rerank=True):
        cands, bm, dn = self.hybrid_search(q, project, depth)
        if not rerank or self.reranker is None or not cands:
            return cands[:k]
        p = self.reranker.predict_proba(self._features(q, cands, bm, dn))[:, 1]
        order = np.argsort(-p)
        return [(cands[j][0], float(p[j])) for j in order[:k]]
