"""Synthetic verification test cases for real PROMISE requirements (ground truth for trace recovery).

Real requirement sentences come from PROMISE_exp. The test-case descriptions are generated here by
templated rewording, because the data set has no tests. About 20 % of requirements get no test, which
creates known coverage gaps. Everything is seeded and reproducible.
"""
from __future__ import annotations

import random
import re

SYN = {
    "system": ["application", "software", "tool"], "product": ["application", "software"],
    "user": ["operator", "end user"], "users": ["operators", "end users"], "display": ["show", "present"],
    "allow": ["let", "enable"], "able": ["capable"], "data": ["information", "records"],
    "report": ["summary"], "reports": ["summaries"], "within": ["in under"], "update": ["refresh"],
    "create": ["add", "make"], "delete": ["remove"], "view": ["see", "look at"], "screen": ["page", "view"],
    "access": ["reach", "use"], "information": ["data", "details"], "store": ["save", "keep"],
    "available": ["reachable", "online"], "error": ["fault", "failure"], "secure": ["protected"],
}
LEAD = re.compile(r"^((the|a|an)\s+)?(\w+\s+){0,3}?(system|product|application|website|software)\s+(shall|must|will|should)\s+(be\s+)?", re.I)
TEMPLATES = ["Verify that {s}.", "Check that {s}.", "Test: confirm the software can {s}.",
             "Demonstrate that {s}.", "Ensure {s} (acceptance test)."]


def reword(text: str, rng: random.Random, drop: float = 0.35, swap: float = 0.85) -> str:
    body = LEAD.sub("", text.strip().rstrip("."))
    words = body.split()
    out = []
    for w in words:
        key = w.lower().strip(",;:")
        if key in SYN and rng.random() < swap:
            out.append(rng.choice(SYN[key]))
        elif len(words) > 6 and not re.search(r"\d", w) and rng.random() < drop:
            continue
        else:
            out.append(w)
    return rng.choice(TEMPLATES).format(s=" ".join(out) or body)


def make_tests(reqs, seed: int = 11, coverage: float = 0.8):
    """reqs: list of Requirement. Returns (tests, gold, uncovered): tests = [(tid, project, text)], gold = {tid: rid}."""
    rng = random.Random(seed)
    tests, gold, uncovered = [], {}, []
    for r in reqs:
        if rng.random() > coverage:
            uncovered.append(r.rid)
            continue
        tid = r.rid.replace("-R", "-T")
        tests.append((tid, r.project, reword(r.text, rng)))
        gold[tid] = r.rid
    return tests, gold, uncovered
