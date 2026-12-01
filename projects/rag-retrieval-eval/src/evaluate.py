import numpy as np
from .corpus import chunk
from .retrieval import Index

METHODS = ["tfidf", "bm25", "bm25_expand"]

def hit(res, q):
    """A hit needs the right document and a chunk that contains the gold sentence."""
    return [r["doc_id"] == q["gold_doc"] and r["start"] <= q["gold_sent"] <= r["end"] for r in res]

def evaluate(docs, questions, size, method, ks=(1, 3, 5)):
    idx = Index(chunk(docs, size)); rr, rec = [], {k: [] for k in ks}; per_type = {}; fails = []
    for q in questions:
        res = idx.top(q["question"], method, 5); h = hit(res, q)
        first = next((i for i, x in enumerate(h) if x), None)
        rr.append(0.0 if first is None else 1.0 / (first + 1))
        for k in ks: rec[k].append(any(h[:k]))
        per_type.setdefault(q["type"], []).append(any(h[:3]))
        if not any(h[:3]): fails.append((q, res[:3]))
    return dict(mrr=float(np.mean(rr)), **{f"recall@{k}": float(np.mean(rec[k])) for k in ks},
                recall3_by_type={t: float(np.mean(v)) for t, v in per_type.items()}), fails

def classify_failure(q, res):
    """Wrong fund = a top result is about the same attribute for a different fund; wrong detail = right fund, wrong sentence; else other."""
    if any(r["doc_id"] == q["gold_doc"] for r in res): return "right_fund_wrong_sentence"
    return "wrong_fund"

def error_analysis(docs, fails):
    by_id = {d["doc_id"]: d for d in docs}; counts = {}; examples = []
    for q, res in fails:
        c = classify_failure(q, res); counts[c] = counts.get(c, 0) + 1
        if len(examples) < 4 and c not in [e["category"] for e in examples]:
            top = res[0]; examples.append(dict(category=c, question=q["question"], gold=f"{q['gold_doc']} sentence {q['gold_sent']}",
                                              top1=f"{top['doc_id']} sentences {top['start']}-{top['end']}: " + " ".join(by_id[top['doc_id']]['sentences'][top['start']:top['end']+1])[:140]))
    return counts, examples
