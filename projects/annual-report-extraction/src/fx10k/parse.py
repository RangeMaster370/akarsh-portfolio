"""Rows to (label, numbers); header rows to fiscal years; table context to a unit scale."""
import re
from dataclasses import dataclass

YEAR = re.compile(r"\b(19[89]\d|20[0-4]\d)\b")
NUM = re.compile(r"(\(\s*)?\$?\s*(\d[\d,]*(?:\.\d+)?)\s*%?\s*(\))?|(?<![\w])[—–-](?![\w])")
LETTERS = re.compile(r"[A-Za-z]{2}")


@dataclass
class Row:
    label: str
    values: list        # floats in column order; None for a dash
    raw: str            # the visible cell texts of the row, joined, for the citation


def parse_row(cells):
    label_i = next((i for i, c in enumerate(cells) if LETTERS.search(c)), None)
    if label_i is None:
        return None
    label = cells[label_i]
    rest = " ".join(c for c in cells[label_i + 1:] if c)
    vals = []
    for m in NUM.finditer(rest):
        if m.group(2) is None:
            vals.append(None)          # a dash means nil in a financial table
            continue
        v = float(m.group(2).replace(",", ""))
        if m.group(1) and (m.group(3) or rest[m.end():].lstrip().startswith(")")):
            v = -v
        vals.append(v)
    return Row(label, vals, " | ".join(c for c in cells if c))


def header_years(rows, look=6):
    """Fiscal years named in the header rows, in column order (the row naming the most years wins)."""
    best = []
    for r in rows[:look]:
        ys = [int(y) for y in YEAR.findall(" ".join(r))]
        if len(ys) > len(best):
            best = ys
    return best


HEAD_UNIT = re.compile(r"\(\s*(?:dollars\s+|amounts\s+)?in\s+(billions|millions|thousands)", re.I)
ANY_UNIT = re.compile(r"\bin\s+(billions|millions|thousands)\b", re.I)
UNIT = {"billions": 1e9, "millions": 1e6, "thousands": 1e3}


def scale_of(text):
    """Unit multiplier from the statement heading, e.g. '(In millions, except per-share amounts)'.
    The last bracketed '(In ...' wins because it is closest to the table; None when no unit is named."""
    hits = HEAD_UNIT.findall(text)
    if hits:
        return UNIT[hits[-1].lower()]
    hits = ANY_UNIT.findall(text)
    return UNIT[hits[0].lower()] if hits else None


SHARE_UNIT = re.compile(r"shares?[^()]{0,60}?\bin\s+(billions|millions|thousands)", re.I)


def share_scale_of(text):
    """Unit for share counts when the heading names one separately, e.g. 'shares ... reflected in thousands'."""
    hits = SHARE_UNIT.findall(text)
    return UNIT[hits[-1].lower()] if hits else None
