"""Run the extractor on every filing in data/filings.json and score it against the filer's XBRL facts."""
import csv, datetime, hashlib, json, os, platform, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(ROOT, "src"))
from fx10k.strip import tables
from fx10k.extract import extract, pick_statement, FIELDS
from fx10k.parse import parse_row, header_years, scale_of
from fx10k.truth import reference, evaluation_set, ROUND1
from fx10k.evaluate import score, summary
from fx10k.consistency import check
OUT = os.path.join(ROOT, "results"); DATA = os.path.join(ROOT, "data")


def where_was_it(tabs, field, year, truth):
    """For a missed value: the visible row of the chosen statement that shows it (the label the rules did not cover)."""
    t = pick_statement(tabs, FIELDS[field][0])
    if t is None:
        return ""
    years = header_years(t.rows)
    if year not in years:
        return ""
    head = t.context[-300:] + " " + " ".join(" ".join(r) for r in t.rows[:3])
    sc = 1.0 if field.startswith("eps") else (scale_of(head) or 1.0)
    for r in (parse_row(c) for c in t.rows):
        if r and len(r.values) == len(years):
            v = r.values[years.index(year)]
            tol = 0.005 if field.startswith("eps") else 0.5 * sc
            if v is not None and abs(abs(v) * (1 if field.startswith("eps") else sc) - abs(truth)) <= tol:
                return r.label
    return ""


def bars_svg(path, title, items):
    W, H, L, R, T, B = 900, 460, 230, 30, 50, 30
    n = len(items); bh = (H - T - B) / n
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="Arial, sans-serif" font-size="12"><rect width="{W}" height="{H}" fill="#fff"/>',
         f'<text x="20" y="28" font-size="15" font-weight="bold" fill="#111827">{title}</text>']
    for k in range(6):
        x = L + k / 5 * (W - L - R)
        o.append(f'<line x1="{x:.1f}" y1="{T-6}" x2="{x:.1f}" y2="{H-B}" stroke="#e5e7eb"/><text x="{x:.1f}" y="{H-B+16}" text-anchor="middle" fill="#374151">{k*20}%</text>')
    for i, (lab, a, b) in enumerate(items):
        y = T + i * bh
        o.append(f'<text x="{L-8}" y="{y+bh*0.7:.1f}" text-anchor="end" fill="#111827">{lab}</text>')
        o.append(f'<rect x="{L}" y="{y+2:.1f}" width="{a*(W-L-R):.1f}" height="{bh*0.38:.1f}" fill="#0f766e"/>')
        o.append(f'<rect x="{L}" y="{y+2+bh*0.42:.1f}" width="{b*(W-L-R):.1f}" height="{bh*0.38:.1f}" fill="#1e3a8a"/>')
    o.append(f'<rect x="{W-260}" y="12" width="12" height="12" fill="#0f766e"/><text x="{W-242}" y="22">development filings</text>')
    o.append(f'<rect x="{W-130}" y="12" width="12" height="12" fill="#1e3a8a"/><text x="{W-112}" y="22">held-out filings</text></svg>')
    open(path, "w").write("\n".join(o))


def main():
    os.makedirs(OUT, exist_ok=True)
    filings = json.load(open(f"{DATA}/filings.json"))
    all_rows, ext_rows, cons_rows, per_company = [], [], [], {}
    for f in filings:
        raw = open(f"{DATA}/raw/{f['document']}", "rb").read()
        tabs = tables(raw)
        ex = extract(tabs)
        ref = evaluation_set(reference(json.load(open(f"{DATA}/reference/{f['cik']}_{f['accession']}.json"))))
        rows = score(ex, ref)
        for r in rows:
            r.update(company=f["company"], split=f["split"], round=1 if r["field"] in ROUND1 else 2)
            if not r["correct"]:
                r["label_in_filing"] = where_was_it(tabs, r["field"], r["year"], r["truth"])
        all_rows += rows
        per_company[f["company"]] = dict(split=f["split"], **summary(rows))
        for e in ex:
            ext_rows.append(dict(company=f["company"], field=e.field, year=e.year, status=e.status, value=e.value, table=e.table,
                                 row_label=e.row_label, cell=e.cell, scale=e.scale, row_text=e.row_text[:300], note=e.note))
        for c in check(ex):
            cons_rows.append(dict(company=f["company"], **c))

    def sub(**kw):
        return [r for r in all_rows if all(r[k] == v for k, v in kw.items())]
    fields = list(FIELDS)
    by_field = {fl: {sp: summary(sub(field=fl, split=sp)) for sp in ("development", "held-out")} for fl in fields}
    misses = [r for r in all_rows if not r["correct"]]
    summary_json = dict(
        filings=len(filings), fields=len(fields),
        development=summary(sub(split="development")), held_out=summary(sub(split="held-out")),
        held_out_round1=summary(sub(split="held-out", round=1)), held_out_round2=summary(sub(split="held-out", round=2)),
        per_company=per_company, per_field=by_field,
        wrong_values=sum(1 for r in all_rows if r.get("wrong")),
        held_out_misses_with_value_visible_in_statement=sum(1 for r in misses if r["split"] == "held-out" and r.get("label_in_filing")),
        consistency_checks=dict(evaluated=len(cons_rows), passed=sum(c["ok"] for c in cons_rows)),
        note="Reference values are the filer's own XBRL facts for the same accession (SEC companyfacts). The extractor reads only visible tables; inline XBRL tags are removed before parsing.")
    json.dump(summary_json, open(f"{OUT}/summary.json", "w"), indent=2)
    for name, rows in (("scores.csv", all_rows), ("extractions.csv", ext_rows), ("consistency.csv", cons_rows),
                       ("misses.csv", [dict(company=r["company"], split=r["split"], field=r["field"], year=r["year"], truth=r["truth"],
                                            concept=r["concept"], status=r["status"], note=r["note"], label_in_filing=r.get("label_in_filing", "")) for r in misses])):
        keys = list(dict.fromkeys(k for r in rows for k in r)) if rows else ["empty"]
        with open(f"{OUT}/{name}", "w", newline="") as fh:
            w = csv.DictWriter(fh, keys); w.writeheader(); w.writerows(rows)
    items = [(fl, by_field[fl]["development"]["accuracy"] or 0, by_field[fl]["held-out"]["accuracy"] or 0) for fl in fields
             if by_field[fl]["development"]["reference_values"] and by_field[fl]["held-out"]["reference_values"]]
    bars_svg(f"{OUT}/accuracy_by_field.svg", "Share of XBRL reference values extracted correctly, by field", items)
    d, h = summary_json["development"], summary_json["held_out"]
    rep = ["# Results", "",
           f"{len(filings)} 10-K filings, {len(fields)} fields, scored against each filer's XBRL facts for the same filing.", "",
           "| split | reference values | answered | correct | wrong | accuracy | precision when answered |", "|---|---|---|---|---|---|---|",
           f"| development (Apple, Coca-Cola, JPMorgan) | {d['reference_values']} | {d['answered']} | {d['correct']} | {d['wrong']} | {d['accuracy']} | {d['precision_when_answered']} |",
           f"| held-out (Microsoft, Goldman Sachs, Visa) | {h['reference_values']} | {h['answered']} | {h['correct']} | {h['wrong']} | {h['accuracy']} | {h['precision_when_answered']} |",
           f"| held-out, first 9 fields | {summary_json['held_out_round1']['reference_values']} | {summary_json['held_out_round1']['answered']} | {summary_json['held_out_round1']['correct']} | {summary_json['held_out_round1']['wrong']} | {summary_json['held_out_round1']['accuracy']} | {summary_json['held_out_round1']['precision_when_answered']} |",
           f"| held-out, {len(FIELDS) - len(ROUND1)} added fields | {summary_json['held_out_round2']['reference_values']} | {summary_json['held_out_round2']['answered']} | {summary_json['held_out_round2']['correct']} | {summary_json['held_out_round2']['wrong']} | {summary_json['held_out_round2']['accuracy']} | {summary_json['held_out_round2']['precision_when_answered']} |",
           "", f"Wrong values returned: {summary_json['wrong_values']}. Accounting identity checks passed: {summary_json['consistency_checks']['passed']} of {summary_json['consistency_checks']['evaluated']}.",
           "", "## Held-out misses (the label the frozen rules did not cover)", "", "| company | field | label in the filing | years |", "|---|---|---|---|"]
    grp = {}
    for r in misses:
        if r["split"] == "held-out":
            grp.setdefault((r["company"], r["field"], r.get("label_in_filing") or "(not found in the chosen statement)"), []).append(str(r["year"]))
    rep += [f"| {c} | {fl} | {lab} | {', '.join(sorted(ys))} |" for (c, fl, lab), ys in sorted(grp.items())]
    open(f"{OUT}/REPORT.md", "w").write("\n".join(rep) + "\n")
    man = {"generated_utc": datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0).isoformat(), "python": platform.python_version(),
           "inputs": json.load(open(f"{DATA}/manifest.json"))["sha256"],
           "results": {fn: hashlib.sha256(open(f"{OUT}/{fn}", "rb").read()).hexdigest() for fn in sorted(os.listdir(OUT)) if fn.endswith((".csv", ".json", ".md", ".svg")) and fn != "manifest.json"}}
    json.dump(man, open(f"{OUT}/manifest.json", "w"), indent=2)
    print(open(f"{OUT}/REPORT.md").read())


if __name__ == "__main__":
    main()
