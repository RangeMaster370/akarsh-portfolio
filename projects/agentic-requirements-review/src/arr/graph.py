"""The multi-agent review graph (LangGraph).

    START ──► classify ──► quality ──┐
      └─────► trace ─────────────────┴─► review (guardrails, human-in-the-loop) ──► report ──► END

classify and trace run in parallel; review waits for both. Each node is a plain function that
returns a partial state update. In interactive mode, review pauses with interrupt() and resumes
with the reviewer's decisions (needs a checkpointer and a thread id).
"""
from __future__ import annotations

import operator
from typing import Annotated, Any, TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.types import interrupt

from . import guardrails, smells


class ReviewState(TypedDict, total=False):
    requirements: list[dict]               # {rid, project, text}
    tests: list[dict]                      # {tid, project, text}
    mode: str                              # "auto" | "interactive"
    categories: dict                       # rid -> {label, confidence}
    raw_findings: Annotated[list[dict], operator.add]
    traces: dict                           # tid -> [[rid, score], ...]
    findings: list[dict]
    rejected: list[dict]
    gaps: list[dict]
    escalations: list[dict]
    decisions: dict
    report: dict
    log: Annotated[list[str], operator.add]


def build_graph(classifier, retriever, extra_checker=None, low_conf: float = 0.5, gap_margin: float = 0.15,
                checkpointer=None):
    def classify(state: ReviewState):
        reqs = state["requirements"]
        preds = classifier.predict([r["text"] for r in reqs])
        cats = {r["rid"]: {"label": l, "confidence": c} for r, (l, c) in zip(reqs, preds)}
        return {"categories": cats, "log": [f"classify: {len(cats)} requirements"]}

    def quality(state: ReviewState):
        out = []
        for r in state["requirements"]:
            cat = state["categories"][r["rid"]]
            for f in smells.check(r["rid"], r["text"], cat["label"]):
                d = f.__dict__.copy()
                if f.smell == "not_measurable":
                    d["confidence"] = round(cat["confidence"], 3)
                out.append(d)
            if extra_checker is not None:
                out += extra_checker.check(r["rid"], r["text"])
        return {"raw_findings": out, "log": [f"quality: {len(out)} raw findings"]}

    def trace(state: ReviewState):
        traces = {}
        for t in state.get("tests", []):
            traces[t["tid"]] = [[rid, round(s, 4)] for rid, s in retriever.search(t["text"], t["project"], k=3)]
        return {"traces": traces, "log": [f"trace: {len(traces)} tests linked"]}

    def review(state: ReviewState):
        texts = {r["rid"]: r["text"] for r in state["requirements"]}
        kept, rejected = guardrails.validate(state.get("raw_findings", []), texts)
        # coverage gaps: requirements that no test traces to (top-1)
        covered = {v[0][0] for v in state.get("traces", {}).values() if v}
        best_in = {}
        for tid, v in state.get("traces", {}).items():
            for rank, (rid, s) in enumerate(v):
                if rank > 0 and (v[0][1] - s) < gap_margin:
                    best_in.setdefault(rid, []).append(tid)   # near-miss: maybe covered after all
        gaps = [{"rid": r["rid"], "near_miss_tests": best_in.get(r["rid"], [])}
                for r in state["requirements"] if state.get("tests") and r["rid"] not in covered]
        esc = [{"kind": "finding", **f} for f in kept if f.get("confidence", 1.0) < low_conf]
        esc += [{"kind": "gap", **g} for g in gaps if g["near_miss_tests"]]
        decisions = {}
        if esc and state.get("mode") == "interactive":
            decisions = interrupt({"question": "Please confirm or reject these items", "items": esc})
        # apply human decisions: rejected items are removed; everything else is kept (conservative default)
        drop = {k for k, v in (decisions or {}).items() if v == "reject"}
        kept = [f for f in kept if f"{f['rid']}:{f['smell']}" not in drop]
        gaps = [g for g in gaps if f"{g['rid']}:gap" not in drop]
        return {"findings": kept, "rejected": rejected, "gaps": gaps, "escalations": esc,
                "decisions": decisions or {}, "log": [f"review: kept {len(kept)}, rejected {len(rejected)}, escalated {len(esc)}"]}

    def report(state: ReviewState):
        by = {}
        for f in state["findings"]:
            by[f["smell"]] = by.get(f["smell"], 0) + 1
        return {"report": {"requirements": len(state["requirements"]), "findings_by_smell": by,
                           "coverage_gaps": len(state["gaps"]), "rejected_by_guardrails": len(state["rejected"]),
                           "escalated_to_human": len(state["escalations"])}}

    g = StateGraph(ReviewState)
    for name, fn in [("classify", classify), ("quality", quality), ("trace", trace), ("review", review), ("report", report)]:
        g.add_node(name, fn)
    g.add_edge(START, "classify")
    g.add_edge(START, "trace")
    g.add_edge("classify", "quality")
    g.add_edge(["quality", "trace"], "review")
    g.add_edge("review", "report")
    g.add_edge("report", END)
    return g.compile(checkpointer=checkpointer)
