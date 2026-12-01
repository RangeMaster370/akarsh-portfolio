"""BM25 keyword ranking (Robertson and Zaragoza 2009), written out so every step is visible."""
from __future__ import annotations

import math
import re
from collections import Counter

STOP = set("the a an of to and or in on for with by be is are shall must will should can that this it as at from all any each".split())


def tokens(text: str) -> list[str]:
    return [t for t in re.findall(r"[a-z0-9]+", text.lower()) if t not in STOP]


class BM25:
    def __init__(self, docs: dict[str, str], k1: float = 1.5, b: float = 0.75):
        self.k1, self.b = k1, b
        self.ids = list(docs)
        self.tf = {i: Counter(tokens(docs[i])) for i in self.ids}
        self.len = {i: sum(self.tf[i].values()) for i in self.ids}
        self.avg = sum(self.len.values()) / max(1, len(self.ids))
        df = Counter(t for i in self.ids for t in self.tf[i])
        n = len(self.ids)
        self.idf = {t: math.log(1 + (n - d + 0.5) / (d + 0.5)) for t, d in df.items()}

    def scores(self, query: str) -> dict[str, float]:
        q = tokens(query)
        out = {}
        for i in self.ids:
            tf, s = self.tf[i], 0.0
            for t in q:
                f = tf.get(t, 0)
                if f:
                    s += self.idf[t] * f * (self.k1 + 1) / (f + self.k1 * (1 - self.b + self.b * self.len[i] / self.avg))
            if s:
                out[i] = s
        return out

    def search(self, query: str, k: int = 50) -> list[tuple[str, float]]:
        return sorted(self.scores(query).items(), key=lambda x: -x[1])[:k]
