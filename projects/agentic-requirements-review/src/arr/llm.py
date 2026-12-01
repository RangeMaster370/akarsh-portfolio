"""Optional hosted-LLM quality checker.

Not used for any reported result (no API key in the build environment). It shows how a hosted model
plugs into the same graph: the model receives the requirement and must answer with JSON findings,
which then pass through exactly the same guardrails as the rule-based findings. The `complete`
callable is injected, so tests use a fake model and the code never needs a key to be tested.
"""
from __future__ import annotations

import json
import os
from typing import Callable

PROMPT = """You review software requirements for safety-critical systems.
Return only JSON: a list of objects {{"rid": str, "smell": one of {smells}, "evidence": exact quote from the text, "confidence": 0..1}}.
Report only defects you can quote. Return [] if there are none.
<requirement id="{rid}">{text}</requirement>"""


class LLMChecker:
    def __init__(self, complete: Callable[[str], str], smells: tuple[str, ...]):
        self.complete, self.smells = complete, smells

    def check(self, rid: str, text: str) -> list[dict]:
        raw = self.complete(PROMPT.format(smells=list(self.smells), rid=rid, text=text))
        try:
            data = json.loads(raw)
        except json.JSONDecodeError:
            return [{"rid": rid, "smell": "__unparseable__", "evidence": raw[:40] or "-", "source": "llm"}]
        out = []
        for d in data if isinstance(data, list) else []:
            if isinstance(d, dict):
                d = {**d, "source": "llm"}
                out.append(d)
        return out


def anthropic_complete(model: str | None = None) -> Callable[[str], str]:  # pragma: no cover
    """Real client. Requires ANTHROPIC_API_KEY, ARR_LLM_MODEL (a current model id) and the `anthropic` package.
    Never called in tests or reported results."""
    import anthropic
    model = model or os.environ["ARR_LLM_MODEL"]
    client = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])

    def complete(prompt: str) -> str:
        msg = client.messages.create(model=model, max_tokens=800, temperature=0,
                                     messages=[{"role": "user", "content": prompt}])
        return msg.content[0].text
    return complete
