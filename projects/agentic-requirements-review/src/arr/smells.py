"""Rule-based requirement quality checks (requirement "smells").

The rules follow common guidance for writing requirements (INCOSE Guide to Writing Requirements,
ISO/IEC/IEEE 29148, EARS). They are deliberately simple and explainable: every finding carries the
exact text span that triggered it, so a reviewer can check it in seconds.
"""
from __future__ import annotations

import random
import re
from dataclasses import dataclass

VAGUE = ["quickly", "fast", "easy", "easily", "user-friendly", "user friendly", "adequate", "sufficient",
         "appropriate", "as appropriate", "efficient", "flexible", "robust", "reasonable", "approximately",
         "normally", "typically", "minimal", "as soon as possible", "state-of-the-art", "intuitive", "seamless"]
ESCAPE = ["if possible", "where possible", "where feasible", "if feasible", "as far as possible",
          "including but not limited to", "etc", "and/or", "to the extent possible", "if necessary"]
MODALS = ["shall", "must", "will", "should", "is required to", "are required to"]
MEASURABLE_CLASSES = {"PE", "A", "SC", "FT"}  # these categories need a number to be testable
NUMBER = re.compile(r"\b\d+(?:[.,]\d+)?\s*(?:%|percent|ms|milliseconds?|s|sec|seconds?|minutes?|hours?|days?|"
                    r"users?|requests?|transactions?|records?|gb|mb|kb|times)?\b", re.I)

SMELLS = ("vague_term", "escape_clause", "not_singular", "no_modal", "not_measurable")


@dataclass(frozen=True)
class Finding:
    rid: str
    smell: str
    evidence: str          # exact substring of the requirement text
    source: str = "rules"  # which check produced it
    confidence: float = 1.0


def _find_phrase(text: str, phrases: list[str]):
    low = text.lower()
    for p in sorted(phrases, key=len, reverse=True):
        m = re.search(r"(?<![a-z])" + re.escape(p) + r"(?![a-z])", low)
        if m:
            return text[m.start():m.end()]
    return None


def check(rid: str, text: str, category: str | None = None) -> list[Finding]:
    out = []
    if (ev := _find_phrase(text, VAGUE)):
        out.append(Finding(rid, "vague_term", ev))
    if (ev := _find_phrase(text, ESCAPE)):
        out.append(Finding(rid, "escape_clause", ev))
    low = text.lower()
    modal_hits = [m.start() for m in re.finditer(r"\b(shall|must)\b", low)]
    if len(modal_hits) >= 2:
        out.append(Finding(rid, "not_singular", text[modal_hits[1]:modal_hits[1] + 5].strip()))
    elif re.search(r"\b(shall|must)\b[^.]*\band (?:shall|must|also)\b", low):
        m = re.search(r"\band (?:shall|must|also)\b", low)
        out.append(Finding(rid, "not_singular", text[m.start():m.end()]))
    if not _find_phrase(text, MODALS):
        out.append(Finding(rid, "no_modal", text[: min(40, len(text))]))
    if category in MEASURABLE_CLASSES and not NUMBER.search(text):
        out.append(Finding(rid, "not_measurable", text[: min(40, len(text))], source="rules+classifier"))
    return out


# ---------------------------------------------------------------- fault injection for evaluation
def inject(text: str, smell: str, rng: random.Random, other: str = "") -> str:
    """Return a copy of a real requirement with one known defect added (ground truth by construction)."""
    t = text.rstrip(". ")
    if smell == "vague_term":
        word = rng.choice(["quickly", "easily", "in a user-friendly way", "as appropriate", "efficiently"])
        if NUMBER.search(t) and rng.random() < 0.5:
            return NUMBER.sub(word, t, count=1) + "."
        return f"{t} {word}."
    if smell == "escape_clause":
        return f"{t} {rng.choice(['where possible', 'if feasible', 'as far as possible', 'if necessary'])}."
    if smell == "not_singular":
        o = other.rstrip(". ")
        o = re.sub(r"^(the|a|an)\s+\w+\s+(shall|must|will|should)\s+", "", o, flags=re.I)
        return f"{t} and shall also {o[0].lower() + o[1:] if o else 'log every change'}."
    if smell == "no_modal":
        return re.sub(r"\b(shall|must|will|should)\b", "can", t, count=1, flags=re.I) + "."
    raise ValueError(smell)
