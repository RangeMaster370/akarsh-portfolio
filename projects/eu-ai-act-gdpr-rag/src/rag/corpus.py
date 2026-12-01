"""Download the official EUR-Lex texts and split them into article chunks.

Standard library only, so the project runs on a plain Python 3.9+ install.
"""
from __future__ import annotations

import hashlib
import html
import json
import re
import urllib.request
from pathlib import Path

SOURCES = {
    "GDPR": ["https://eur-lex.europa.eu/legal-content/EN/TXT/HTML/?uri=CELEX:32016R0679",
             "https://publications.europa.eu/resource/celex/32016R0679",
             "https://eur-lex.europa.eu/eli/reg/2016/679/oj/eng"],
    "AI Act": ["https://eur-lex.europa.eu/legal-content/EN/TXT/HTML/?uri=CELEX:32024R1689",
               "https://publications.europa.eu/resource/celex/32024R1689",
               "https://eur-lex.europa.eu/eli/reg/2024/1689/oj/eng"],
}
MIN_BYTES = 100_000  # a real text is several hundred kB; an empty or challenge page is not
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_0) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36"

ARTICLE_RE = re.compile(r"^Article\s+(\d+)\s*$")
END_RE = re.compile(r"^(ANNEX\b|This Regulation shall be binding in its entirety)")


def download(urls: list[str], dest: Path) -> dict:
    """Try each official URL until one returns a full document (EUR-Lex sometimes serves an empty bot-check page)."""
    tried = []
    for url in urls:
        try:
            req = urllib.request.Request(url, headers={
                "User-Agent": UA, "Accept-Language": "eng, en;q=0.9",
                "Accept": "application/xhtml+xml, text/html;q=0.9, */*;q=0.5"})
            with urllib.request.urlopen(req, timeout=120) as r:
                raw, final = r.read(), r.geturl()
        except Exception as e:  # noqa: BLE001
            tried.append(f"{url}: {e}")
            continue
        tried.append(f"{url}: {len(raw)} bytes")
        if len(raw) >= MIN_BYTES and b"Article" in raw:
            dest.write_bytes(raw)
            return {"url": url, "final_url": final, "file": dest.name, "bytes": len(raw),
                    "sha256": hashlib.sha256(raw).hexdigest()}
    raise RuntimeError(f"No full text for {dest.name}. Tried: {tried}. Save the EUR-Lex page from your browser "
                       f"(File > Save Page As, 'Webpage, HTML only') as data/{dest.name} and run again.")


def html_to_lines(raw: str) -> list[str]:
    raw = re.sub(r"(?is)<(script|style)\b.*?</\1>", " ", raw)
    raw = re.sub(r"(?i)<br\s*/?>|</(p|div|tr|li|h\d|td)>", "\n", raw)
    text = html.unescape(re.sub(r"<[^>]+>", " ", raw))
    lines = [re.sub(r"\s+", " ", ln).strip() for ln in text.split("\n")]
    return [ln for ln in lines if ln]


def split_articles(lines: list[str], law: str) -> list[dict]:
    """Return one record per article: number, title and body text."""
    arts: list[dict] = []
    cur = None
    for i, ln in enumerate(lines):
        if END_RE.match(ln) and cur is not None:
            arts.append(cur)
            cur = None
            if ln.startswith("ANNEX") or ln.startswith("This Regulation"):
                break
            continue
        m = ARTICLE_RE.match(ln)
        if m:
            if cur is not None:
                arts.append(cur)
            title = lines[i + 1] if i + 1 < len(lines) else ""
            cur = {"law": law, "article": int(m.group(1)), "title": title, "lines": []}
            continue
        if cur is not None and ln != cur["title"]:
            cur["lines"].append(ln)
    if cur is not None:
        arts.append(cur)
    # keep the first occurrence of each number (the HTML has no repeats in the enacting terms)
    seen, out = set(), []
    for a in arts:
        if a["article"] in seen:
            continue
        seen.add(a["article"])
        a["text"] = " ".join(a.pop("lines"))
        out.append(a)
    return out


def chunk_articles(arts: list[dict], max_words: int = 220, overlap: int = 40) -> list[dict]:
    """Window long articles; every chunk keeps its law and article number."""
    chunks = []
    for a in arts:
        words = a["text"].split()
        step = max_words - overlap
        starts = range(0, max(len(words) - overlap, 1), step) if len(words) > max_words else [0]
        for k, s in enumerate(starts):
            body = " ".join(words[s : s + max_words])
            chunks.append({
                "id": f"{a['law']}|{a['article']}|{k}",
                "law": a["law"],
                "article": a["article"],
                "title": a["title"],
                "text": f"{a['law']} Article {a['article']} ({a['title']}): {body}",
            })
    return chunks


def build(data_dir: Path) -> dict:
    data_dir.mkdir(parents=True, exist_ok=True)
    prov, all_chunks, counts = [], [], {}
    for law, urls in SOURCES.items():
        url = urls[0]
        fn = data_dir / ("raw_" + law.replace(" ", "_").lower() + ".html")
        dl = Path.home() / "Downloads" / fn.name  # copy saved from the browser, if present
        if not (fn.exists() and fn.stat().st_size >= MIN_BYTES) and dl.exists() and dl.stat().st_size >= MIN_BYTES:
            fn.write_bytes(dl.read_bytes())
        if fn.exists() and fn.stat().st_size >= MIN_BYTES:
            raw = fn.read_bytes()
            prov.append({"url": url, "file": fn.name, "bytes": len(raw),
                         "sha256": hashlib.sha256(raw).hexdigest(), "note": "existing file reused (saved earlier)"})
        else:
            prov.append(download(urls, fn))
        lines = html_to_lines(fn.read_text("utf-8", errors="replace"))
        arts = split_articles(lines, law)
        counts[law] = len(arts)
        (data_dir / f"articles_{law.replace(' ', '_').lower()}.json").write_text(json.dumps(arts, indent=1))
        all_chunks += chunk_articles(arts)
    with (data_dir / "chunks.jsonl").open("w") as f:
        for c in all_chunks:
            f.write(json.dumps(c) + "\n")
    info = {"provenance": prov, "articles": counts, "chunks": len(all_chunks)}
    (data_dir / "provenance.json").write_text(json.dumps(info, indent=1))
    return info
