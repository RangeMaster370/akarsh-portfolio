"""Evaluation of each agent and of the whole graph. Every number in results/ comes from these functions."""
from __future__ import annotations

import random
import re
import time

import numpy as np
from sklearn.metrics import accuracy_score, f1_score

from . import guardrails, smells
from .store import MemoryStore
from .system import TRACE_PROJECTS, TUNE_PROJECT


def eval_classifier(sys_):
    texts, gold = [r.text for r in sys_.test], [r.label for r in sys_.test]
    pred = sys_.classifier.predict(texts)
    lab = [p for p, _ in pred]
    conf = np.array([c for _, c in pred])
    correct = np.array([a == b for a, b in zip(lab, gold)])
    hi = conf >= 0.5
    per_class = dict(zip(sorted(set(gold)), f1_score(gold, lab, labels=sorted(set(gold)), average=None, zero_division=0)))
    fn = lambda xs: ["F" if x == "F" else "NFR" for x in xs]
    return {
        "test_requirements": len(gold),
        "accuracy_12_class": accuracy_score(gold, lab),
        "macro_f1_12_class": f1_score(gold, lab, average="macro", zero_division=0),
        "accuracy_functional_vs_nonfunctional": accuracy_score(fn(gold), fn(lab)),
        "share_confidence_below_0_5": float((~hi).mean()),
        "accuracy_when_confidence_ge_0_5": float(correct[hi].mean()) if hi.any() else None,
        "accuracy_when_confidence_lt_0_5": float(correct[~hi].mean()) if (~hi).any() else None,
        "f1_by_class": {k: float(v) for k, v in per_class.items()},
    }


def eval_smells(sys_, seed: int = 3):
    rng = random.Random(seed)
    reqs = sys_.test
    cats = {r.rid: l for r, (l, _) in zip(reqs, sys_.classifier.predict([r.text for r in reqs]))}
    base = {r.rid: {f.smell for f in smells.check(r.rid, r.text, cats[r.rid])} for r in reqs}
    flag_rate = {s: sum(s in base[r.rid] for r in reqs) / len(reqs) for s in smells.SMELLS}
    detect, examples = {}, {}
    for s in ("vague_term", "escape_clause", "not_singular", "no_modal"):
        pool = [r for r in reqs if s not in base[r.rid]]
        if s == "no_modal":
            pool = [r for r in pool if re.search(r"\b(shall|must|will|should)\b", r.text, re.I)
                    and len(re.findall(r"\b(shall|must|will|should|is required to|are required to)\b", r.text, re.I)) == 1]
        hits, n = 0, 0
        for r in pool:
            other = rng.choice(reqs).text
            t = smells.inject(r.text, s, rng, other)
            found = {f.smell for f in smells.check(r.rid, t, cats[r.rid])}
            hits += s in found; n += 1
            examples.setdefault(s, t)
        detect[s] = {"injected": n, "detected": hits, "rate": hits / n if n else None}
    # not_measurable: remove the numbers from real performance/availability/scalability/fault-tolerance requirements
    meas = [r for r in reqs if r.label in smells.MEASURABLE_CLASSES and smells.NUMBER.search(r.text)]
    hits = 0
    for r in meas:
        t = re.sub(r"\s+", " ", smells.NUMBER.sub("", r.text))
        label, _ = sys_.classifier.predict([t])[0]
        hits += "not_measurable" in {f.smell for f in smells.check(r.rid, t, label)}
        examples.setdefault("not_measurable", t)
    detect["not_measurable"] = {"injected": len(meas), "detected": hits, "rate": hits / len(meas) if meas else None,
                                "note": "depends on the classifier agent recognising the category"}
    return {"detection_on_injected_defects": detect, "flag_rate_on_unmodified_requirements": flag_rate,
            "examples_of_injected_defects": examples}


def _rank_metrics(results, gold):
    r1 = r3 = mrr = 0.0
    for tid, ranked in results.items():
        ids = [i for i, _ in ranked]
        g = gold[tid]
        r1 += ids[:1] == [g]; r3 += g in ids[:3]
        mrr += 1.0 / (ids.index(g) + 1) if g in ids else 0.0
    n = len(results)
    return {"tests": n, "recall@1": r1 / n, "recall@3": r3 / n, "mrr": mrr / n}


def eval_trace(sys_):
    R = sys_.retriever
    out = {}
    for split_name, projects in (("tune_project_8", {TUNE_PROJECT}), ("heldout_projects_3_46", set(TRACE_PROJECTS) - {TUNE_PROJECT})):
        tests = [t for t in sys_.tests if t[1] in projects]
        methods = {
            "bm25": lambda q, p: R.bm25_search(q, p, 10),
            "dense_pgvector" if "pgvector" in sys_.store_name else "dense_memory": lambda q, p: R.dense_search(q, p, 10),
            "hybrid_rrf": lambda q, p: R.search(q, p, k=10, rerank=False),
            "hybrid_rrf_rerank": lambda q, p: R.search(q, p, k=10, rerank=True),
        }
        out[split_name] = {m: _rank_metrics({tid: fn(q, p) for tid, p, q in tests}, sys_.gold) for m, fn in methods.items()}
    return out


def eval_store_agreement(sys_):
    """Compare pgvector's approximate HNSW search with exact NumPy search on the same vectors."""
    R = sys_.retriever
    ids = list(R.reqs)
    mem = MemoryStore(sys_.embedder.dim)
    mem.upsert(ids, [R.projects[i] for i in ids], sys_.embedder.encode([R.reqs[i] for i in ids]))
    overlap, top1 = [], 0
    for tid, p, q in sys_.tests:
        v = sys_.embedder.encode([q])[0]
        a = [i for i, _ in R.store.search(v, 5, p)]
        b = [i for i, _ in mem.search(v, 5, p)]
        overlap.append(len(set(a) & set(b)) / 5); top1 += a[:1] == b[:1]
    return {"store": sys_.store_name, "queries": len(sys_.tests), "top5_overlap_mean": float(np.mean(overlap)),
            "top1_agreement": top1 / len(sys_.tests)}


def eval_guardrails(sys_, seed: int = 5):
    rng = random.Random(seed)
    reqs = sys_.test
    texts = {r.rid: r.text for r in reqs}
    good = [f.__dict__ for r in reqs for f in smells.check(r.rid, r.text)]
    bad = []
    for r in reqs[:40]:
        kind = rng.choice(["fake_id", "fake_evidence", "bad_label", "bad_confidence", "empty_evidence"])
        f = {"rid": r.rid, "smell": "vague_term", "evidence": r.text.split()[0], "confidence": 0.9, "kind": kind}
        if kind == "fake_id": f["rid"] = "P99-R999"
        if kind == "fake_evidence": f["evidence"] = "within 3 milliseconds under full load"
        if kind == "bad_label": f["smell"] = "too_long"
        if kind == "bad_confidence": f["confidence"] = 1.7
        if kind == "empty_evidence": f["evidence"] = ""
        bad.append(f)
    kept_good, rej_good = guardrails.validate(good, texts)
    kept_bad, rej_bad = guardrails.validate([{k: v for k, v in b.items() if k != "kind"} for b in bad], texts)
    kinds = {}
    for b in bad:
        kinds[b["kind"]] = kinds.get(b["kind"], 0) + 1
    return {"valid_findings": len(good), "valid_kept": len(kept_good), "corrupted_findings": len(bad),
            "corrupted_rejected": len(rej_bad), "corrupted_by_kind": kinds}


def eval_graph(sys_, graph):
    held = set(TRACE_PROJECTS) - {TUNE_PROJECT}
    reqs = [r for r in sys_.reqs if r.project in held]
    tests = [t for t in sys_.tests if t[1] in held]
    state = {"requirements": [{"rid": r.rid, "project": r.project, "text": r.text} for r in reqs],
             "tests": [{"tid": tid, "project": p, "text": q} for tid, p, q in tests], "mode": "auto"}
    t0 = time.perf_counter()
    out = graph.invoke(state)
    dt = time.perf_counter() - t0
    truth = set(r for r in sys_.uncovered if int(r[1:3]) in held)
    flagged = {g["rid"] for g in out["gaps"]}
    tp = len(truth & flagged)
    return {"requirements": len(reqs), "tests": len(tests), "report": out["report"], "log": out["log"],
            "gap_detection": {"true_gaps": len(truth), "flagged": len(flagged), "correct": tp,
                              "precision": tp / len(flagged) if flagged else None, "recall": tp / len(truth) if truth else None},
            "runtime_seconds": round(dt, 3), "ms_per_requirement": round(1000 * dt / len(reqs), 2),
            "sample_findings": out["findings"][:6]}
