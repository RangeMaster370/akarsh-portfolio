"""Load the public PROMISE_exp requirements data set (CC BY-SA 3.0, Lima et al. 2019, expanded from tera-PROMISE NFR)."""
from __future__ import annotations

import csv
import io
import random
from dataclasses import dataclass
from pathlib import Path

DATA = Path(__file__).resolve().parents[2] / "data" / "PROMISE_exp.arff"
CLASSES = {
    "F": "Functional", "A": "Availability", "L": "Legal", "LF": "Look and feel", "MN": "Maintainability",
    "O": "Operability", "PE": "Performance", "SC": "Scalability", "SE": "Security", "US": "Usability",
    "FT": "Fault tolerance", "PO": "Portability",
}


@dataclass(frozen=True)
class Requirement:
    rid: str
    project: int
    text: str
    label: str


def _clean(text: str) -> str:
    return " ".join(text.replace("\\'", "'").split())


def load(path: Path = DATA) -> list[Requirement]:
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    start = next(i for i, l in enumerate(lines) if l.strip().upper() == "@DATA") + 1
    body = "\n".join(l for l in lines[start:] if l.strip() and not l.startswith("%"))
    reader = csv.reader(io.StringIO(body), quotechar="'", escapechar="\\", skipinitialspace=True)
    out, n = [], {}
    for row in reader:
        if len(row) < 3:
            continue
        project, text, label = int(row[0]), _clean(",".join(row[1:-1])), row[-1].strip()
        n[project] = n.get(project, 0) + 1
        out.append(Requirement(f"P{project:02d}-R{n[project]:03d}", project, text, label))
    return out


def split(reqs: list[Requirement], test_frac: float = 0.25, seed: int = 7):
    """Stratified train/test split by label (fixed seed)."""
    rng = random.Random(seed)
    by = {}
    for r in reqs:
        by.setdefault(r.label, []).append(r)
    train, test = [], []
    for label in sorted(by):
        items = by[label][:]
        rng.shuffle(items)
        k = max(1, round(len(items) * test_frac))
        test += items[:k]
        train += items[k:]
    return train, test
