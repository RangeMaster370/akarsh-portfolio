"""Metrics and SVG plots for the RAG evaluation."""
from __future__ import annotations

import re
import statistics


def norm(s: str) -> str:
    """Lower-case and drop spaces and punctuation, so 20 000 000 matches 20,000,000."""
    return re.sub(r"[^a-z0-9]", "", s.lower())


def gold_set(q: dict) -> set[tuple[str, int]]:
    arts = q["article"] if isinstance(q["article"], list) else [q["article"]]
    return {(q["law"], int(a)) for a in arts}


def retrieval_metrics(rows: list[dict], key: str, k: int = 3) -> dict:
    """rows carry q (question) and key -> ranked list of (law, article)."""
    inscope = [r for r in rows if r["q"]["in_scope"]]
    hits, rr = 0, 0.0
    for r in inscope:
        g = gold_set(r["q"])
        ranked = [tuple(x) for x in r[key]]
        if any(a in g for a in ranked[:k]):
            hits += 1
        for pos, a in enumerate(ranked):
            if a in g:
                rr += 1 / (pos + 1)
                break
    n = len(inscope) or 1
    return {"n": len(inscope), f"hit@{k}": round(hits / n, 3), "mrr": round(rr / n, 3)}


def answer_metrics(rows: list[dict], price_per_mtok: float | None = None) -> dict:
    ins = [r for r in rows if r["q"]["in_scope"]]
    oos = [r for r in rows if not r["q"]["in_scope"]]
    cite_ok = sum(1 for r in ins if not r["refused"] and gold_set(r["q"]) & set(map(tuple, r["cited"])))
    no_cite = sum(1 for r in ins if not r["refused"] and not r["cited"])
    fact_ok = sum(1 for r in ins if not r["refused"] and all(norm(e) in norm(r["answer"]) for e in r["q"].get("expect", [])))
    false_ref = sum(1 for r in ins if r["refused"])
    true_ref = sum(1 for r in oos if r["refused"])
    lat = [r["latency_s"] for r in rows]
    ptok = [r["prompt_tokens"] for r in rows]
    otok = [r["output_tokens"] for r in rows]
    n_in, n_oos = len(ins) or 1, len(oos) or 1
    out = {
        "n_in_scope": len(ins), "n_out_of_scope": len(oos),
        "correct_citation_rate": round(cite_ok / n_in, 3),
        "expected_fact_rate": round(fact_ok / n_in, 3),
        "answers_without_citation": no_cite,
        "false_refusal_rate": round(false_ref / n_in, 3),
        "correct_refusal_rate": round(true_ref / n_oos, 3) if oos else None,
        "latency_median_s": round(statistics.median(lat), 2) if lat else None,
        "latency_p90_s": round(sorted(lat)[int(0.9 * (len(lat) - 1))], 2) if lat else None,
        "prompt_tokens_mean": round(statistics.mean(ptok)) if ptok else None,
        "output_tokens_mean": round(statistics.mean(otok)) if otok else None,
    }
    if price_per_mtok is not None and ptok:
        out["est_cost_per_query_eur"] = round((statistics.mean(ptok) + statistics.mean(otok)) * price_per_mtok / 1e6, 5)
        out["est_price_per_mtok_eur"] = price_per_mtok
    return out


def svg_bars(title: str, labels: list[str], values: list[float], ylabel: str, fmt: str = "{:.0%}") -> str:
    W, H, L, B, T = 900, 460, 90, 70, 60
    ph, pw = H - B - T, W - L - 40
    vmax = max(values + [1e-9])
    bw = pw / max(len(values), 1) * 0.6
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="Helvetica, Arial, sans-serif">',
             '<rect width="100%" height="100%" fill="white"/>',
             f'<text x="{W/2}" y="34" text-anchor="middle" font-size="20" fill="#222">{title}</text>',
             f'<line x1="{L}" y1="{T+ph}" x2="{L+pw}" y2="{T+ph}" stroke="#888"/>',
             f'<text x="22" y="{T+ph/2}" font-size="14" fill="#555" transform="rotate(-90 22 {T+ph/2})" text-anchor="middle">{ylabel}</text>']
    for i, (lab, v) in enumerate(zip(labels, values)):
        cx = L + pw * (i + 0.5) / len(values)
        h = ph * v / vmax
        parts.append(f'<rect x="{cx-bw/2:.1f}" y="{T+ph-h:.1f}" width="{bw:.1f}" height="{h:.1f}" fill="#1f6f8b"/>')
        parts.append(f'<text x="{cx:.1f}" y="{T+ph-h-8:.1f}" text-anchor="middle" font-size="15" fill="#222">{fmt.format(v)}</text>')
        parts.append(f'<text x="{cx:.1f}" y="{T+ph+24:.1f}" text-anchor="middle" font-size="14" fill="#333">{lab}</text>')
    parts.append("</svg>")
    return "\n".join(parts)
