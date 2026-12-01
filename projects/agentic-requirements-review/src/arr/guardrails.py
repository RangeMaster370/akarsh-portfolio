"""Output guardrails applied to every finding, whichever check or model produced it.

A finding is kept only if it (1) matches the schema, (2) uses an allowed smell label,
(3) cites a requirement ID that exists, and (4) quotes evidence that really occurs in that
requirement's text. Rejected findings are counted, never silently fixed.
"""
from __future__ import annotations

from pydantic import BaseModel, Field, ValidationError

from .smells import SMELLS


class FindingModel(BaseModel):
    rid: str = Field(min_length=1)
    smell: str
    evidence: str = Field(min_length=1)
    source: str = "rules"
    confidence: float = Field(ge=0.0, le=1.0, default=1.0)


def validate(raw_findings: list[dict], texts: dict[str, str]):
    kept, rejected = [], []
    for raw in raw_findings:
        try:
            f = FindingModel(**raw)
        except ValidationError as e:
            rejected.append({"finding": raw, "reason": f"schema: {e.errors()[0]['msg']}"})
            continue
        if f.smell not in SMELLS:
            rejected.append({"finding": raw, "reason": "unknown smell label"})
        elif f.rid not in texts:
            rejected.append({"finding": raw, "reason": "cites a requirement that does not exist"})
        elif f.evidence.lower() not in texts[f.rid].lower():
            rejected.append({"finding": raw, "reason": "evidence not found in requirement text"})
        else:
            kept.append(f.model_dump())
    return kept, rejected
