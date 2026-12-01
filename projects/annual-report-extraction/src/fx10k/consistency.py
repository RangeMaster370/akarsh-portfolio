"""Accounting identities that can flag a wrong extraction without any answer key."""

IDENTITIES = [
    ("assets_equal_liabilities_and_equity", lambda v: v["total_assets"] - v["liabilities_and_equity"], ["total_assets", "liabilities_and_equity"]),
    ("gross_profit_equals_revenue_minus_cost", lambda v: v["revenue"] - v["cost_of_revenue"] - v["gross_profit"], ["revenue", "cost_of_revenue", "gross_profit"]),
    ("current_assets_within_total", lambda v: max(0.0, v["current_assets"] - v["total_assets"]), ["current_assets", "total_assets"]),
    ("liabilities_within_total", lambda v: max(0.0, v["total_liabilities"] - v["liabilities_and_equity"]), ["total_liabilities", "liabilities_and_equity"]),
]


def check(extractions):
    """Evaluate each identity for each year where all its inputs were extracted.
    Returns rows (identity, year, gap, ok); the tolerance is one display unit per input."""
    vals, unit = {}, {}
    for e in extractions:
        if e.status == "found":
            vals.setdefault(e.year, {})[e.field] = e.value
            unit.setdefault(e.year, {})[e.field] = e.scale or 1.0
    out = []
    for year, v in sorted(vals.items()):
        for name, fn, needs in IDENTITIES:
            if all(n in v for n in needs):
                gap = fn(v)
                tol = sum(unit[year][n] for n in needs)
                out.append(dict(identity=name, year=year, gap=gap, ok=abs(gap) <= tol))
    return out
