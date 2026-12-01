"""Thin client for a local Ollama server, plus the answer prompt and citation parser."""
from __future__ import annotations

import hashlib
import json
import re
import time
import urllib.request

OLLAMA = "http://localhost:11434"
REFUSAL = "NOT IN SOURCES"

SYSTEM_PROMPT = """You answer questions about the EU GDPR and the EU AI Act using ONLY the numbered sources given.
Rules:
1. If the sources do not contain the answer, reply exactly: NOT IN SOURCES
2. Otherwise answer in at most three sentences, in plain English.
3. End with one line: Sources: <law> Article <n>[, <law> Article <n>]
   where <law> is GDPR or AI Act, citing only articles that support the answer.
4. Never use knowledge outside the sources."""

PROMPT_HASH = hashlib.sha256(SYSTEM_PROMPT.encode()).hexdigest()[:16]


def _post(path: str, body: dict, timeout: int = 300) -> dict:
    req = urllib.request.Request(OLLAMA + path, data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read())


def embed(texts: list[str], model: str) -> list[list[float]]:
    return _post("/api/embed", {"model": model, "input": texts})["embeddings"]


def build_context(chunks: list[dict]) -> str:
    return "\n\n".join(f"[{i + 1}] {c['text']}" for i, c in enumerate(chunks))


def answer(question: str, ctx_chunks: list[dict], model: str, attempts: int = 3) -> dict:
    """One answer; retries a stalled request, and returns an ERROR answer (scored as a miss) if all attempts fail."""
    user = f"Sources:\n{build_context(ctx_chunks)}\n\nQuestion: {question}"
    body = {"model": model, "stream": False, "keep_alive": "30m",
            "options": {"temperature": 0, "seed": 7, "num_ctx": 8192, "num_predict": 300},
            "messages": [{"role": "system", "content": SYSTEM_PROMPT}, {"role": "user", "content": user}]}
    t0 = time.perf_counter()
    for i in range(attempts):
        try:
            r = _post("/api/chat", body, timeout=120)
            break
        except Exception as e:  # noqa: BLE001
            print(f"\n  request failed ({e}); retry {i + 1}/{attempts - 1}" if i < attempts - 1 else f"\n  request failed ({e}); scored as a miss")
    else:
        return {"text": "ERROR: no answer", "latency_s": round(time.perf_counter() - t0, 3),
                "prompt_tokens": 0, "output_tokens": 0, "error": True}
    return {"text": r["message"]["content"].strip(),
            "latency_s": round(time.perf_counter() - t0, 3),
            "prompt_tokens": r.get("prompt_eval_count", 0),
            "output_tokens": r.get("eval_count", 0)}


CITE_RE = re.compile(r"(GDPR|AI\s*Act)\s*,?\s*Art(?:icle|\.)?\s*(\d+)", re.I)


def parse_citations(text: str) -> set[tuple[str, int]]:
    out = set()
    for law, n in CITE_RE.findall(text):
        out.add(("GDPR" if law.upper() == "GDPR" else "AI Act", int(n)))
    return out


def is_refusal(text: str) -> bool:
    return REFUSAL in text.upper()
