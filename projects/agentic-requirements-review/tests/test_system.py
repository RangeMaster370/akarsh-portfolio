import asyncio
import os

import pytest
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import Command

from arr.graph import build_graph
from arr.store import MemoryStore


def test_classifier_beats_majority_baseline(system):
    pred = [p for p, _ in system.classifier.predict([r.text for r in system.test])]
    acc = sum(p == r.label for p, r in zip(pred, system.test)) / len(system.test)
    majority = sum(r.label == "F" for r in system.test) / len(system.test)
    assert acc > majority + 0.2


def test_trace_recovery_on_heldout_project(system):
    tests = [t for t in system.tests if t[1] == 46]
    hits = sum(system.retriever.search(q, p, k=3)[0][0] == system.gold[tid] for tid, p, q in tests)
    assert hits / len(tests) > 0.85


def test_project_filter_is_respected(system):
    q = system.tests[0][2]
    assert all(rid.startswith("P46") for rid, _ in system.retriever.dense_search(q, 46, 10))


def _state(system, project=46, n=20):
    reqs = [r for r in system.reqs if r.project == project][:n]
    rids = {r.rid for r in reqs}
    tests = [t for t in system.tests if t[1] == project and system.gold[t[0]] in rids]
    return reqs, {"requirements": [{"rid": r.rid, "project": r.project, "text": r.text} for r in reqs],
                  "tests": [{"tid": a, "project": b, "text": c} for a, b, c in tests], "mode": "auto"}


def test_graph_runs_both_branches_and_finds_known_gaps(system):
    reqs, state = _state(system)
    out = build_graph(system.classifier, system.retriever).invoke(state)
    assert any(l.startswith("classify") for l in out["log"]) and any(l.startswith("trace") for l in out["log"])
    truth = {r.rid for r in reqs} - {system.gold[t["tid"]] for t in state["tests"]}
    assert truth <= {g["rid"] for g in out["gaps"]}


def test_removing_a_test_creates_a_gap(system):
    """Fault injection: delete the test of one covered requirement; the graph must report it as a gap."""
    reqs, state = _state(system)
    victim = state["tests"].pop(0)
    out = build_graph(system.classifier, system.retriever).invoke(state)
    assert system.gold[victim["tid"]] in {g["rid"] for g in out["gaps"]}


def test_human_in_the_loop_pause_and_resume(system):
    g = build_graph(system.classifier, system.retriever, checkpointer=InMemorySaver(), low_conf=1.01)
    reqs = [{"rid": "X1", "project": 46, "text": "The system shall respond quickly where possible."}]
    cfg = {"configurable": {"thread_id": "t1"}}
    first = g.invoke({"requirements": reqs, "mode": "interactive"}, cfg)
    items = first["__interrupt__"][0].value["items"]
    assert {i["smell"] for i in items} == {"vague_term", "escape_clause"}
    final = g.invoke(Command(resume={"X1:vague_term": "reject"}), cfg)
    assert [f["smell"] for f in final["findings"]] == ["escape_clause"]


@pytest.mark.skipif(not os.environ.get("ARR_DATABASE_URL"), reason="needs PostgreSQL with pgvector")
def test_pgvector_matches_exact_search(system):
    from arr.store import PgVectorStore
    R = system.retriever
    ids = list(R.reqs)
    vecs = system.embedder.encode([R.reqs[i] for i in ids])
    pg, mem = PgVectorStore(os.environ["ARR_DATABASE_URL"], system.embedder.dim, table="test_chunks"), MemoryStore(system.embedder.dim)
    for s in (pg, mem):
        s.upsert(ids, [R.projects[i] for i in ids], vecs)
    agree = 0
    for tid, p, q in system.tests[:50]:
        v = system.embedder.encode([q])[0]
        agree += pg.search(v, 1, p)[0][0] == mem.search(v, 1, p)[0][0]
    pg.close()
    assert agree >= 48


def test_mcp_server_tools():
    from mcp import Client
    from arr.mcp_server import server

    async def run():
        async with Client(server) as c:
            names = sorted(t.name for t in (await c.list_tools()).tools)
            res = await c.call_tool("check_requirement", {"text": "The system shall respond quickly.", "rid": "M1"})
            return names, res
    names, res = asyncio.run(run())
    assert names == ["check_requirement", "classify_requirement", "trace_test"]
    assert res.structured_content["result"][0]["evidence"] == "quickly"
