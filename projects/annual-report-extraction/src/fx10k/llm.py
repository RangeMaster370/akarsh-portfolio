"""Optional language-model fallback for rows the rules abstain on. Not run in the reported results (no API key).

The model only sees the visible rows of the chosen statement. Its answer is accepted only if
(1) it parses as the expected JSON, (2) the quoted row label exists verbatim in that table, and
(3) the number it returns appears in that row for the requested year column. Otherwise the field stays abstained.
"""
import json
import re
from .parse import parse_row, header_years

PROMPT = """You read one financial statement table from a US 10-K. Find the row that reports: {field_desc}.
Answer with JSON only: {{"row_label": "<copy the row label exactly>", "value": <number as shown for {year}, or null>}}
If no row reports this, answer {{"row_label": null, "value": null}}.

Columns are fiscal years: {years}
Rows:
{rows}"""


def ask(complete, table, field_desc, year):
    """complete(prompt) -> str is injected, so any model client (or a stub in tests) can be used."""
    years = header_years(table.rows)
    rows = [r for r in (parse_row(c) for c in table.rows) if r and r.values]
    listing = "\n".join(f"- {r.label}: {r.values}" for r in rows)
    raw = complete(PROMPT.format(field_desc=field_desc, year=year, years=years, rows=listing))
    try:
        ans = json.loads(re.search(r"\{.*\}", raw, re.S).group(0))
    except (AttributeError, ValueError):
        return None, "unparseable answer"
    if not ans.get("row_label") or ans.get("value") is None:
        return None, "model abstained"
    match = [r for r in rows if r.label == ans["row_label"]]
    if not match:
        return None, "quoted row label not in the table"
    if year not in years:
        return None, "year not in the table"
    shown = match[0].values[years.index(year)] if len(match[0].values) == len(years) else None
    if shown is None or abs(abs(float(ans["value"])) - abs(shown)) > 1e-9:
        return None, "value does not appear in the quoted row for that year"
    return shown, "verified against the table"
