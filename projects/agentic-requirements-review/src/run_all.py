"""Run every evaluation and write results/ (summary.json, CSVs, SVG plots, REPORT.md, manifest.json).

Usage:  ARR_DATABASE_URL="postgresql://..." python src/run_all.py      (pgvector)
        python src/run_all.py                                          (exact in-memory store)
"""
import asyncio
import csv
import datetime
import hashlib
import json
import os
import platform
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
OUT = os.path.join(ROOT, "results")

from langgraph.checkpoint.memory import InMemorySaver  # noqa: E402
from langgraph.types import Command  # noqa: E402

from arr import evaluate as ev  # noqa: E402
from arr.graph import build_graph  # noqa: E402
from arr.svgplot import bar_plot  # noqa: E402
from arr.system import build  # noqa: E402


def hitl_demo(sys_):
    """Interactive mode: the graph pauses at review, a scripted reviewer answers (rejects the first item, accepts the rest), the run resumes."""
    g = build_graph(sys_.classifier, sys_.retriever, checkpointer=InMemorySaver(), low_conf=0.9)
    import re
    from arr.smells import NUMBER, MEASURABLE_CLASSES
    # demo input: 8 real performance/availability requirements with their numbers removed
    reqs = [r for r in sys_.test if r.label in MEASURABLE_CLASSES and NUMBER.search(r.text)][:8]
    items_in = [{"rid": r.rid, "project": r.project, "text": re.sub(r"\s+", " ", NUMBER.sub("", r.text))} for r in reqs]
    cfg = {"configurable": {"thread_id": "demo-1"}}
    first = g.invoke({"requirements": items_in, "mode": "interactive"}, cfg)
    pending = first.get("__interrupt__", [])
    items = pending[0].value["items"] if pending else []
    decision = {f"{i['rid']}:{i['smell']}": ("reject" if n == 0 else "accept") for n, i in enumerate(items) if i["kind"] == "finding"}
    final = g.invoke(Command(resume=decision), cfg)
    rejected = {k for k, v in decision.items() if v == "reject"}
    final_keys = {f"{f['rid']}:{f['smell']}" for f in final["findings"]}
    return {"input": "8 real performance/availability requirements with their numbers removed",
            "paused_for_review": bool(pending), "items_shown_to_reviewer": len(items), "reviewer_rejected": len(rejected),
            "rejected_items_removed": bool(rejected) and not (rejected & final_keys), "final_findings": len(final["findings"]),
            "resumed_from_checkpoint": final.get("report") is not None}


async def mcp_demo():
    from mcp import Client
    from arr.mcp_server import server
    async with Client(server) as client:
        tools = await client.list_tools()
        res = await client.call_tool("check_requirement", {"text": "The system shall respond quickly where possible.", "rid": "DEMO-1"})
        cls = await client.call_tool("classify_requirement", {"text": "The system shall respond to a search request within 2 seconds."})
        def payload(r):
            return r.structured_content if r.structured_content is not None else json.loads(r.content[0].text)
        return {"tools": sorted(t.name for t in tools.tools), "check_requirement_demo": payload(res),
                "classify_requirement_demo": payload(cls)}


def main():
    os.makedirs(OUT, exist_ok=True)
    sys_ = build()
    graph = build_graph(sys_.classifier, sys_.retriever)
    s = {"data": {"source": "PROMISE_exp (Lima et al. 2019; tera-PROMISE NFR by Cleland-Huang), CC BY-SA 3.0",
                  "requirements": len(sys_.reqs), "train": len(sys_.train), "test": len(sys_.test),
                  "trace_projects": [8, 3, 46], "synthetic_tests": len(sys_.tests), "requirements_without_test": len(sys_.uncovered)},
         "llm": "none: offline mode (rules + trained classifier). Hosted-LLM checker is implemented and unit-tested with a fake model only.",
         "vector_store": sys_.store_name}
    s["classifier"] = ev.eval_classifier(sys_)
    s["smells"] = ev.eval_smells(sys_)
    s["trace"] = ev.eval_trace(sys_)
    s["store_agreement"] = ev.eval_store_agreement(sys_)
    s["guardrails"] = ev.eval_guardrails(sys_)
    s["graph"] = ev.eval_graph(sys_, graph)
    s["human_in_the_loop"] = hitl_demo(sys_)
    s["mcp"] = asyncio.run(mcp_demo())
    json.dump(s, open(f"{OUT}/summary.json", "w"), indent=2, default=str)

    rows = [{"split": sp, "method": m, **v} for sp, d in s["trace"].items() for m, v in d.items()]
    with open(f"{OUT}/trace_metrics.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    det = s["smells"]["detection_on_injected_defects"]
    with open(f"{OUT}/smell_detection.csv", "w", newline="") as f:
        w = csv.writer(f); w.writerow(["smell", "injected", "detected", "rate", "flag_rate_unmodified"])
        for k, v in det.items():
            w.writerow([k, v["injected"], v["detected"], round(v["rate"], 4), round(s["smells"]["flag_rate_on_unmodified_requirements"][k], 4)])
    held = s["trace"]["heldout_projects_3_46"]
    bar_plot(f"{OUT}/trace_recall_heldout.svg", "Trace recovery recall@1, held-out projects 3 and 46",
             list(held), [v["recall@1"] for v in held.values()])
    bar_plot(f"{OUT}/smell_detection.svg", "Detection rate on injected defects (real PROMISE requirements)",
             list(det), [v["rate"] for v in det.values()])
    f1 = s["classifier"]["f1_by_class"]
    bar_plot(f"{OUT}/classifier_f1.svg", "Classifier agent F1 by category (held-out 25 %)", list(f1), list(f1.values()))

    c, g, st, gr, h = s["classifier"], s["graph"], s["store_agreement"], s["guardrails"], s["human_in_the_loop"]
    rep = ["# Results", "",
           f"Data: {s['data']['requirements']} real requirements from the public PROMISE_exp set (CC BY-SA 3.0). "
           f"Test cases for trace recovery are synthetic ({s['data']['synthetic_tests']}, generated from requirements of projects 8, 3 and 46; "
           f"{s['data']['requirements_without_test']} requirements deliberately left without a test). No LLM was called: {s['llm']}", "",
           f"Vector store: {s['vector_store']}.", "",
           "## Classifier agent (held-out 25 %)", "",
           f"- 12-class accuracy {c['accuracy_12_class']:.3f}, macro F1 {c['macro_f1_12_class']:.3f}; functional vs non-functional accuracy {c['accuracy_functional_vs_nonfunctional']:.3f}.",
           f"- Confidence below 0.5 on {c['share_confidence_below_0_5']:.1%} of requirements; accuracy {c['accuracy_when_confidence_ge_0_5']:.3f} above and {c['accuracy_when_confidence_lt_0_5']:.3f} below that threshold. This is why low-confidence findings go to a human.", "",
           "## Quality checks: injected defects in real requirements", "",
           "| defect | injected | detected | rate | flag rate on unmodified requirements |", "|---|---|---|---|---|"]
    rep += [f"| {k} | {v['injected']} | {v['detected']} | {v['rate']:.3f} | {s['smells']['flag_rate_on_unmodified_requirements'][k]:.3f} |" for k, v in det.items()]
    rep += ["", "The flag rate on unmodified requirements is not a false-positive rate: real requirements do contain vague terms and missing values. It shows how much reviewer attention the check asks for.", "",
            "## Trace recovery (test case to requirement)", "", "| split | method | tests | recall@1 | recall@3 | MRR |", "|---|---|---|---|---|---|"]
    rep += [f"| {r['split']} | {r['method']} | {r['tests']} | {r['recall@1']:.3f} | {r['recall@3']:.3f} | {r['mrr']:.3f} |" for r in rows]
    rep += ["", "The reranker was trained on project 8 only; projects 3 and 46 are held out.", "",
            "## pgvector HNSW vs exact search", "", f"- {st['queries']} queries: top-1 agreement {st['top1_agreement']:.3f}, mean top-5 overlap {st['top5_overlap_mean']:.3f}.", "",
            "## Guardrails (fault injection)", "",
            f"- {gr['valid_kept']} of {gr['valid_findings']} valid findings kept; {gr['corrupted_rejected']} of {gr['corrupted_findings']} corrupted findings rejected ({gr['corrupted_by_kind']}).", "",
            "## Whole graph on held-out projects 3 and 46", "",
            f"- {g['requirements']} requirements, {g['tests']} tests, {g['runtime_seconds']} s ({g['ms_per_requirement']} ms per requirement).",
            f"- Report: {g['report']}",
            f"- Coverage gaps: {g['gap_detection']['correct']} of {g['gap_detection']['true_gaps']} real gaps found; {g['gap_detection']['flagged']} flagged (precision {g['gap_detection']['precision']:.3f}, recall {g['gap_detection']['recall']:.3f}).", "",
            "## Human in the loop", "",
            f"- Input: {h['input']}. Run paused for review: {h['paused_for_review']}; {h['items_shown_to_reviewer']} items shown; reviewer rejected {h['reviewer_rejected']}; rejected items removed from the result: {h['rejected_items_removed']}; final findings {h['final_findings']}; resumed from checkpoint: {h['resumed_from_checkpoint']}.", "",
            "## MCP server", "", f"- Tools: {', '.join(s['mcp']['tools'])}. Demo call results are in summary.json."]
    open(f"{OUT}/REPORT.md", "w").write("\n".join(rep) + "\n")
    man = {"generated_utc": datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0).isoformat(), "python": platform.python_version(),
           "results": {fn: hashlib.sha256(open(f"{OUT}/{fn}", "rb").read()).hexdigest() for fn in sorted(os.listdir(OUT)) if fn != "manifest.json"}}
    json.dump(man, open(f"{OUT}/manifest.json", "w"), indent=2)
    print(open(f"{OUT}/REPORT.md").read())


if __name__ == "__main__":
    main()
