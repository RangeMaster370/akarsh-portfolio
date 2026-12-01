"""MCP server exposing the review checks as tools (MCP Python SDK v2, MCPServer).

Run locally over stdio:   python -m arr.mcp_server
Any MCP client (desktop chat apps, IDEs, agent frameworks) can then call the tools.
"""
from __future__ import annotations

from mcp.server.mcpserver import MCPServer

from . import guardrails, smells
from .system import build

server = MCPServer("requirements-review")
_SYSTEM = None


def system():
    global _SYSTEM
    if _SYSTEM is None:
        _SYSTEM = build()
    return _SYSTEM


@server.tool()
def classify_requirement(text: str) -> dict:
    """Classify one requirement into a PROMISE category (F = functional, PE = performance, SE = security, ...)
    and return the classifier's confidence."""
    label, conf = system().classifier.predict([text])[0]
    return {"label": label, "confidence": round(conf, 3)}


@server.tool()
def check_requirement(text: str, rid: str = "REQ-1") -> list[dict]:
    """Check one requirement for quality defects (vague terms, escape clauses, several requirements in one,
    missing modal verb, performance-type requirement without a measurable value). Every finding quotes evidence."""
    label, _ = system().classifier.predict([text])[0]
    raw = [f.__dict__ for f in smells.check(rid, text, label)]
    kept, _ = guardrails.validate(raw, {rid: text})
    return kept


@server.tool()
def trace_test(test_description: str, project: int) -> list[dict]:
    """Return the three requirements of a PROMISE project (8, 3 or 46) most likely verified by this test description."""
    hits = system().retriever.search(test_description, project, k=3)
    reqs = {r.rid: r.text for r in system().reqs}
    return [{"rid": rid, "score": round(s, 3), "text": reqs[rid]} for rid, s in hits]


if __name__ == "__main__":  # pragma: no cover
    server.run()   # stdio transport by default
