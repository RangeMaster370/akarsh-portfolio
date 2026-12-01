import json

from arr import guardrails, smells
from arr.llm import LLMChecker

TEXT = {"R1": "The system shall respond quickly."}


def test_valid_finding_is_kept():
    kept, rej = guardrails.validate([{"rid": "R1", "smell": "vague_term", "evidence": "quickly"}], TEXT)
    assert len(kept) == 1 and rej == []


def test_corrupted_findings_are_rejected():
    bad = [
        {"rid": "R9", "smell": "vague_term", "evidence": "quickly"},                    # unknown requirement
        {"rid": "R1", "smell": "vague_term", "evidence": "within 3 ms"},                # evidence not in text
        {"rid": "R1", "smell": "too_long", "evidence": "quickly"},                      # unknown label
        {"rid": "R1", "smell": "vague_term", "evidence": "quickly", "confidence": 1.7},  # schema
        {"rid": "R1", "smell": "vague_term", "evidence": ""},                           # schema
    ]
    kept, rej = guardrails.validate(bad, TEXT)
    assert kept == [] and len(rej) == 5


def test_hallucinating_llm_is_filtered():
    """Fault injection: a fake model invents a requirement ID and a quote. Both must be dropped."""
    fake = lambda prompt: json.dumps([
        {"rid": "R1", "smell": "vague_term", "evidence": "quickly", "confidence": 0.9},
        {"rid": "R7", "smell": "vague_term", "evidence": "quickly", "confidence": 0.9},
        {"rid": "R1", "smell": "escape_clause", "evidence": "if possible", "confidence": 0.8},
    ])
    raw = LLMChecker(fake, smells.SMELLS).check("R1", TEXT["R1"])
    kept, rej = guardrails.validate(raw, TEXT)
    assert [k["evidence"] for k in kept] == ["quickly"] and len(rej) == 2


def test_unparseable_llm_output_is_rejected():
    raw = LLMChecker(lambda p: "Sure! Here are the issues...", smells.SMELLS).check("R1", TEXT["R1"])
    kept, rej = guardrails.validate(raw, TEXT)
    assert kept == [] and len(rej) == 1
