"""TF-IDF and BM25 retrievers in NumPy, with optional domain query expansion."""
import re
import numpy as np

SYN = {"charge": ["fee"], "levy": ["fee"], "annual": ["year"], "reference": ["benchmark", "index"], "judge": ["performance", "measure"],
       "interval": ["every"], "adjust": ["rebalance"], "weights": ["holdings"], "cap": ["maximum", "exceed"], "exposure": ["net", "assets"],
       "barred": ["excludes"], "sort": ["activities"], "buy": ["subscriptions"], "sell": ["redemptions"], "start": ["initial"], "put": ["investment"],
       "much": ["minimum"], "share": ["percent"]}
STOP = set("the of a an in to for is are does do what which how on at be by its it and or any".split())

def tok(t):
    return [w for w in re.findall(r"[a-z0-9]+", t.lower()) if w not in STOP]

class Index:
    def __init__(self, chunks):
        self.chunks = chunks; self.docs = [tok(c["text"]) for c in chunks]
        vocab = sorted({w for d in self.docs for w in d}); self.v = {w: i for i, w in enumerate(vocab)}
        tf = np.zeros((len(self.docs), len(vocab)))
        for i, d in enumerate(self.docs):
            for w in d: tf[i, self.v[w]] += 1
        self.tf = tf; n = len(self.docs); df = (tf > 0).sum(axis=0)
        self.idf_tfidf = np.log((1 + n) / (1 + df)) + 1
        self.idf_bm25 = np.log(1 + (n - df + 0.5) / (df + 0.5))
        self.len = tf.sum(axis=1); self.avg = self.len.mean()
        w = tf * self.idf_tfidf; self.tfidf = w / np.maximum(np.linalg.norm(w, axis=1, keepdims=True), 1e-12)

    def _q(self, q, expand):
        ws = tok(q)
        if expand: ws = ws + [s for w in ws for s in SYN.get(w, [])]
        return [w for w in ws if w in self.v]

    def score(self, q, method):
        if method.startswith("tfidf"):
            ws = self._q(q, method.endswith("expand")); qv = np.zeros(len(self.v))
            for w in ws: qv[self.v[w]] += self.idf_tfidf[self.v[w]]
            return self.tfidf @ (qv / max(np.linalg.norm(qv), 1e-12))
        ws = self._q(q, method.endswith("expand")); k1, b = 1.5, 0.75; s = np.zeros(len(self.docs))
        for w in ws:
            j = self.v[w]; f = self.tf[:, j]
            s += self.idf_bm25[j] * f * (k1 + 1) / (f + k1 * (1 - b + b * self.len / self.avg))
        return s

    def top(self, q, method, k=5):
        s = self.score(q, method); order = np.argsort(-s, kind="stable")[:k]
        return [dict(rank=r + 1, score=float(s[i]), **{kk: self.chunks[i][kk] for kk in ("doc_id", "start", "end")}) for r, i in enumerate(order)]
