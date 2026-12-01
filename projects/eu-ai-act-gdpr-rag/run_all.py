#!/usr/bin/env python3
"""EU AI Act and GDPR RAG assistant: build the corpus, run retrieval and answers, write results.

  python3 run_all.py fetch                 # download EUR-Lex texts, chunk by article
  python3 run_all.py run --split dev       # tune on the development questions
  python3 run_all.py run --split heldout   # final run, prompt frozen by hash
Needs a local Ollama server with the chat and embedding models pulled.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import platform
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))

from rag import corpus, evaluate, llm, retrieve  # noqa: E402

DATA, RES = ROOT / "data", ROOT / "results"
EXPECTED_ARTICLES = {"GDPR": 99, "AI Act": 113}


def cmd_fetch(_a) -> int:
    info = corpus.build(DATA)
    print(json.dumps(info, indent=1))
    validate_questions()
    bad = {k: v for k, v in info["articles"].items() if v != EXPECTED_ARTICLES[k]}
    if bad:
        print(f"WARNING: article counts differ from the official numbering: {bad}")
        return 1
    return 0


def validate_questions() -> dict:
    """Check every expected fact against the official article text before any model run."""
    arts = {}
    for law in EXPECTED_ARTICLES:
        for a in json.loads((DATA / f"articles_{law.replace(' ', '_').lower()}.json").read_text()):
            arts[(law, a["article"])] = evaluate.norm(a["title"] + " " + a["text"])
    qs = json.loads((DATA / "questions.json").read_text())
    invalid = {}
    for q in qs:
        if not q["in_scope"]:
            continue
        text = arts.get((q["law"], q["article"]), "")
        if not text:
            invalid[q["id"]] = "article not found"
        elif not all(evaluate.norm(e) in text for e in q["expect"]):
            invalid[q["id"]] = "expected fact not in article text"
    rep = {"checked": sum(q["in_scope"] for q in qs), "invalid": invalid}
    (DATA / "questions_validation.json").write_text(json.dumps(rep, indent=1))
    print(f"questions checked against the law text: {rep['checked']}, invalid: {len(invalid)} {invalid}")
    return rep


def load_chunks() -> list[dict]:
    return [json.loads(l) for l in (DATA / "chunks.jsonl").read_text().splitlines() if l.strip()]


def embeddings(chunks: list[dict], model: str) -> list[list[float]]:
    cache = DATA / f"emb_{model.replace(':', '_').replace('/', '_')}.json"
    sig = hashlib.sha256("".join(c["text"] for c in chunks).encode()).hexdigest()
    if cache.exists():
        d = json.loads(cache.read_text())
        if d.get("sig") == sig:
            return d["vectors"]
    vecs: list[list[float]] = []
    for i in range(0, len(chunks), 16):
        vecs += llm.embed(["search_document: " + c["text"] for c in chunks[i:i + 16]], model)
        print(f"  embedded {len(vecs)}/{len(chunks)}", end="\r")
    cache.write_text(json.dumps({"sig": sig, "model": model, "vectors": vecs}))
    return vecs


def cmd_run(a) -> int:
    qs_all = json.loads((DATA / "questions.json").read_text())
    invalid = json.loads((DATA / "questions_validation.json").read_text())["invalid"]
    qs = [q for q in qs_all if (a.split == "all" or q["split"] == a.split) and q["id"] not in invalid]
    q_hash = hashlib.sha256((DATA / "questions.json").read_bytes()).hexdigest()[:16]
    out_dir = RES / a.split
    out_dir.mkdir(parents=True, exist_ok=True)
    freeze = RES / "heldout_freeze.json"
    if a.split == "heldout":
        if freeze.exists():
            f = json.loads(freeze.read_text())
            if (f["prompt_hash"], f["questions_hash"]) != (llm.PROMPT_HASH, q_hash) and not a.force:
                print("Held-out set already run with a different prompt or question file. Use --force to override.")
                return 2
        freeze.write_text(json.dumps({"prompt_hash": llm.PROMPT_HASH, "questions_hash": q_hash,
                                      "chat_model": a.chat_model, "embed_model": a.embed_model,
                                      "frozen_at": time.strftime("%Y-%m-%d %H:%M")}, indent=1))

    chunks = load_chunks()
    bm25 = retrieve.BM25([c["text"] for c in chunks])
    vecs = embeddings(chunks, a.embed_model)
    rows = []
    for n, q in enumerate(qs, 1):
        qv = llm.embed(["search_query: " + q["question"]], a.embed_model)[0]
        r_b = retrieve.rank(bm25.scores(q["question"]))
        r_v = retrieve.rank(retrieve.cosine_scores(qv, vecs))
        r_h = retrieve.rrf([r_b, r_v])
        ctx = [chunks[i] for i in r_h[:a.k]]
        ans = llm.answer(q["question"], ctx, a.chat_model)
        cited = sorted(llm.parse_citations(ans["text"]))
        rows.append({"q": q,
                     "bm25": retrieve.top_articles(r_b, chunks, 10),
                     "vector": retrieve.top_articles(r_v, chunks, 10),
                     "hybrid": retrieve.top_articles(r_h, chunks, 10),
                     "context_ids": [c["id"] for c in ctx],
                     "answer": ans["text"], "cited": cited,
                     "refused": llm.is_refusal(ans["text"]),
                     "latency_s": ans["latency_s"], "prompt_tokens": ans["prompt_tokens"],
                     "output_tokens": ans["output_tokens"], "error": ans.get("error", False)})
        print(f"  {n}/{len(qs)} {q['id']} {ans['latency_s']}s", end="\r")
    print()

    summary = {
        "split": a.split, "questions": len(qs), "requests_failed": sum(r["error"] for r in rows), "excluded_invalid_questions": sorted(invalid),
        "retrieval": {m: evaluate.retrieval_metrics(rows, m) for m in ("bm25", "vector", "hybrid")},
        "answers": evaluate.answer_metrics(rows, a.price_per_mtok),
        "config": {"chat_model": a.chat_model, "embed_model": a.embed_model, "context_chunks": a.k,
                   "prompt_hash": llm.PROMPT_HASH, "questions_hash": q_hash,
                   "chunks": len(chunks), "python": platform.python_version(),
                   "run_at": time.strftime("%Y-%m-%d %H:%M")},
    }
    (out_dir / "summary.json").write_text(json.dumps(summary, indent=1))
    (out_dir / "answers.jsonl").write_text("\n".join(json.dumps(r) for r in rows) + "\n")
    hm = [summary["retrieval"][m]["hit@3"] for m in ("bm25", "vector", "hybrid")]
    (out_dir / "retrieval_hit3.svg").write_text(evaluate.svg_bars(
        f"Correct article in top 3 ({a.split} questions)", ["BM25", "Vector", "Hybrid (RRF)"], hm, "share of questions"))
    am = summary["answers"]
    labels, vals = ["Correct citation", "Expected fact", "Correct refusal"], [am["correct_citation_rate"], am["expected_fact_rate"], am["correct_refusal_rate"] or 0]
    (out_dir / "answer_quality.svg").write_text(evaluate.svg_bars(
        f"Answer checks ({a.split} questions)", labels, vals, "share of questions"))
    files = sorted(p.name for p in out_dir.iterdir())
    (out_dir / "manifest.json").write_text(json.dumps({
        "files": {f: hashlib.sha256((out_dir / f).read_bytes()).hexdigest() for f in files if f != "manifest.json"}}, indent=1))
    print(json.dumps(summary, indent=1))
    return 0


def main() -> int:
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("fetch").set_defaults(fn=cmd_fetch)
    r = sub.add_parser("run")
    r.add_argument("--split", choices=["dev", "heldout", "all"], default="dev")
    r.add_argument("--chat-model", default="qwen2.5:3b")
    r.add_argument("--embed-model", default="nomic-embed-text")
    r.add_argument("--k", type=int, default=5, help="chunks passed to the model")
    r.add_argument("--price-per-mtok", type=float, default=None,
                   help="optional EUR price per million tokens for a cost estimate")
    r.add_argument("--force", action="store_true")
    r.set_defaults(fn=cmd_run)
    a = p.parse_args()
    return a.fn(a)


if __name__ == "__main__":
    sys.exit(main())
