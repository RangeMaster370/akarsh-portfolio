"""Assemble the components from the public data: classifier, embeddings, vector store, hybrid retriever."""
from __future__ import annotations

import os
from dataclasses import dataclass

from .classify import CategoryClassifier
from .data import load, split
from .embed import LSAEmbedder
from .retrieve import HybridRetriever
from .store import make_store
from .tracegen import make_tests

TRACE_PROJECTS = (8, 3, 46)   # the three largest PROMISE_exp projects
TUNE_PROJECT = 8              # reranker is trained on this project only; 3 and 46 are held out


@dataclass
class System:
    reqs: list
    train: list
    test: list
    classifier: CategoryClassifier
    embedder: LSAEmbedder
    retriever: HybridRetriever
    tests: list
    gold: dict
    uncovered: list
    store_name: str


def build(dsn: str | None = None, dim: int = 128, seed: int = 7) -> System:
    dsn = dsn if dsn is not None else os.environ.get("ARR_DATABASE_URL")
    reqs = load()
    train, test = split(reqs, seed=seed)
    clf = CategoryClassifier(seed).fit([r.text for r in train], [r.label for r in train])
    trace_reqs = [r for r in reqs if r.project in TRACE_PROJECTS]
    emb = LSAEmbedder(dim, seed).fit([r.text for r in reqs])   # unsupervised fit on requirement text only
    store = make_store(dim, dsn)
    retr = HybridRetriever({r.rid: r.text for r in trace_reqs}, {r.rid: r.project for r in trace_reqs}, emb, store)
    tests, gold, uncovered = make_tests(trace_reqs)
    retr.fit_reranker([(t, p, gold[tid]) for tid, p, t in tests if p == TUNE_PROJECT])
    return System(reqs, train, test, clf, emb, retr, tests, gold, uncovered, store.name)
