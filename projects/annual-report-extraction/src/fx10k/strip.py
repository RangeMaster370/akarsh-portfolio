"""Turn an inline-XBRL 10-K into visible tables only.

The XBRL tags inside the HTML carry the answers (concept names, contexts, exact values), so the
extractor must never see them. This module drops the hidden ix:header block, scripts, styles and
anything styled display:none, then keeps only the text a human reader would see.
"""
import re
from dataclasses import dataclass, field
from lxml import html

_WS = re.compile(r"\s+")


def _text(el):
    return _WS.sub(" ", "".join(el.itertext())).replace("​", "").strip()


@dataclass
class Table:
    index: int
    context: str                 # visible text just before the table (headings, "in millions")
    rows: list = field(default_factory=list)   # each row: list of visible cell strings


def load_visible(raw: bytes):
    doc = html.fromstring(raw)
    drop = doc.xpath("//*[local-name()='header' and starts-with(name(),'ix:')]")
    drop += doc.xpath("//script|//style")
    drop += [e for e in doc.iter() if isinstance(e.tag, str) and "display:none" in (e.get("style") or "").replace(" ", "").lower()]
    for e in drop:
        if e.getparent() is not None:
            e.getparent().remove(e)
    return doc


def tables(raw: bytes, context_chars: int = 400):
    """Visible tables in document order, each with the visible text that precedes it."""
    doc = load_visible(raw)
    out, buf = [], []
    body = doc.find(".//body") if doc.find(".//body") is not None else doc
    for el in body.iter():
        if not isinstance(el.tag, str):
            continue
        if el.tag == "table":
            rows = []
            for tr in el.iter("tr"):
                cells = [_text(td) for td in tr if isinstance(td.tag, str) and td.tag in ("td", "th")]
                if any(cells):
                    rows.append(cells)
            if rows:
                out.append(Table(len(out), " ".join(buf)[-context_chars:], rows))
            buf = []
        elif el.tag in ("p", "div", "span") and el.text and el.text.strip() and el.getparent() is not None and not _inside_table(el):
            buf.append(_WS.sub(" ", el.text.strip()))
            if len(buf) > 40:
                buf = buf[-40:]
    return out


def _inside_table(el):
    p = el.getparent()
    while p is not None:
        if p.tag == "table":
            return True
        p = p.getparent()
    return False


def visible_text(raw: bytes) -> str:
    return _text(load_visible(raw))
