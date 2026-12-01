"""BM25, vector search and reciprocal-rank fusion (standard library only)."""
from __future__ import annotations

import math
import re
from collections import Counter

STOP = set("""a an the of to in for on and or by is are be with as that this which at from it its
any shall may such where who what when how does do under not no if than other into their those""".split())


def tokens(text: str) -> list[str]:
    return [t for t in re.findall(r"[a-z0-9]+", text.lower()) if t not in STOP and len(t) > 1]


class BM25:
    def __init__(self, docs: list[str], k1: float = 1.5, b: float = 0.75):
        self.k1, self.b = k1, b
        self.docs = [Counter(tokens(d)) for d in docs]
        self.lens = [sum(d.values()) for d in self.docs]
        self.avg = sum(self.lens) / max(len(self.lens), 1)
        df = Counter(t for d in self.docs for t in d)
        n = len(self.docs)
        self.idf = {t: math.log(1 + (n - c + 0.5) / (c + 0.5)) for t, c in df.items()}

    def scores(self, query: str) -> list[float]:
        q = tokens(query)
        out = []
        for d, L in zip(self.docs, self.lens):
            s = 0.0
            for t in q:
                f = d.get(t, 0)
                if f:
                    s += self.idf[t] * f * (self.k1 + 1) / (f + self.k1 * (1 - self.b + self.b * L / self.avg))
            out.append(s)
        return out


def cosine_scores(q: list[float], mat: list[list[float]]) -> list[float]:
    qn = math.sqrt(sum(x * x for x in q)) or 1.0
    out = []
    for v in mat:
        vn = math.sqrt(sum(x * x for x in v)) or 1.0
        out.append(sum(a * b for a, b in zip(q, v)) / (qn * vn))
    return out


def rank(scores: list[float]) -> list[int]:
    return sorted(range(len(scores)), key=lambda i: -scores[i])


def rrf(rankings: list[list[int]], k: int = 60) -> list[int]:
    acc: dict[int, float] = {}
    for r in rankings:
        for pos, i in enumerate(r):
            acc[i] = acc.get(i, 0.0) + 1.0 / (k + pos + 1)
    return sorted(acc, key=lambda i: -acc[i])


def top_articles(order: list[int], chunks: list[dict], k: int) -> list[tuple[str, int]]:
    """First k distinct (law, article) pairs in rank order."""
    out: list[tuple[str, int]] = []
    for i in order:
        key = (chunks[i]["law"], chunks[i]["article"])
        if key not in out:
            out.append(key)
        if len(out) == k:
            break
    return out
