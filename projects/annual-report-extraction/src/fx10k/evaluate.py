"""Score extractions against the XBRL reference."""


def correct(pred, truth, field, scale):
    if field in ("eps_diluted", "eps_basic"):
        return abs(pred - truth) <= 0.005 + 1e-9
    tol = 0.5 * (scale or 1.0)               # a figure shown in millions is exact to half a million
    return abs(pred - truth) <= tol + 1e-6


def score(extractions, ref):
    """One row per reference value: the extraction for that field and year, if any, and whether it matches."""
    by = {(e.field, e.year): e for e in extractions}
    rows = []
    for (field, year), (truth, concept) in sorted(ref.items()):
        e = by.get((field, year))
        if e is None:              # no extraction at all for this value counts as an abstention, never as skipped
            rows.append(dict(field=field, year=year, truth=truth, concept=concept, status="abstain", pred=None,
                             correct=False, table=None, row_label="", row_text="", note="no extraction for this year"))
            continue
        ok = e.status == "found" and correct(e.value, truth, field, e.scale)
        rows.append(dict(field=field, year=year, truth=truth, concept=concept, status=e.status, pred=e.value,
                         correct=ok, wrong=e.status == "found" and not ok, table=e.table, row_label=e.row_label,
                         row_text=e.row_text, note=e.note))
    return rows


def summary(rows):
    n = len(rows); found = [r for r in rows if r["status"] == "found"]
    ok = sum(r["correct"] for r in rows)
    return dict(reference_values=n, answered=len(found), correct=ok, wrong=len(found) - ok,
                accuracy=round(ok / n, 3) if n else None,
                precision_when_answered=round(ok / len(found), 3) if found else None,
                coverage=round(len(found) / n, 3) if n else None)
