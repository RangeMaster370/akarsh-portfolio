import random

from arr import smells
from arr.bm25 import BM25
from arr.data import load, split
from arr.retrieve import rrf


def test_promise_loads_all_rows():
    reqs = load()
    assert len(reqs) == 969
    assert {r.label for r in reqs} == {"F", "A", "L", "LF", "MN", "O", "PE", "SC", "SE", "US", "FT", "PO"}
    assert len({r.rid for r in reqs}) == 969


def test_split_is_stratified_disjoint_and_repeatable():
    reqs = load()
    a, b = split(reqs)
    a2, b2 = split(reqs)
    assert {r.rid for r in a} & {r.rid for r in b} == set()
    assert [r.rid for r in b] == [r.rid for r in b2]
    assert {r.label for r in b} == {r.label for r in reqs}


def test_each_rule_fires_and_quotes_evidence():
    cases = {
        "vague_term": "The system shall respond quickly.",
        "escape_clause": "The system shall encrypt backups where possible.",
        "not_singular": "The system shall log in users and shall send weekly reports.",
        "no_modal": "The report is generated every night.",
    }
    for smell, text in cases.items():
        found = {f.smell: f.evidence for f in smells.check("R1", text)}
        assert smell in found, smell
        assert found[smell].lower() in text.lower()


def test_clean_requirement_has_no_findings():
    assert smells.check("R1", "The system shall refresh the display every 60 seconds.", "PE") == []


def test_measurable_category_without_number_is_flagged():
    f = smells.check("R1", "The system shall be available to all users.", "A")
    assert [x.smell for x in f] == ["not_measurable"]
    assert smells.check("R1", "The system shall be available to all users.", "F") == []


def test_injected_defects_are_detected():
    rng = random.Random(1)
    base = "The system shall refresh the display every 60 seconds."
    for smell in ("escape_clause", "no_modal", "not_singular"):
        t = smells.inject(base, smell, rng, "The system shall export reports as PDF.")
        assert smell in {f.smell for f in smells.check("R1", t)}, (smell, t)


def test_bm25_ranks_exact_match_first():
    b = BM25({"a": "The system shall export reports as PDF", "b": "Users shall log in with a password"})
    assert b.search("export PDF reports")[0][0] == "a"


def test_rrf_matches_formula():
    s = rrf([["x", "y"], ["y", "x"]], k=60)
    assert abs(s["x"] - (1 / 61 + 1 / 62)) < 1e-12 and abs(s["x"] - s["y"]) < 1e-12
