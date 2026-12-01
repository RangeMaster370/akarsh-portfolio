"""Run the pipeline on the real N-PORT, GLEIF and ECB files; verify it independently; prove the checks on injected faults."""
import collections, csv, datetime, hashlib, json, os, platform, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(ROOT, "src"))
from fundrec import pipeline as pl
from fundrec.inject import faults
OUT = os.path.join(ROOT, "results"); DATA = os.path.join(ROOT, "data")


def build(inp):
    con = pl.connect(); pl.load(con, inp); pl.build(con)
    return con


def independent_currency_totals(inp):
    """Currency totals straight from the parsed XML in Python, without SQLite, to compare with the SQL mart."""
    t = collections.defaultdict(float)
    for h in inp["holdings"]:
        t[(h["accession"], h["cur_cd"])] += float(h["val_usd"])
    return t


def svg_fx(path, rows):
    """Deviation of the funds' rates from the ECB reference, per currency, both quarter ends."""
    W, H, L, R, T, B = 900, 460, 60, 20, 50, 60
    curs = sorted({r[1] for r in rows}); periods = sorted({r[0] for r in rows})
    val = {(p, c): v for p, c, v in rows}
    lo, hi = -120, 120
    fy = lambda v: T + (hi - v) / (hi - lo) * (H - T - B)
    gw = (W - L - R) / len(curs); bw = gw * 0.36
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="Arial, sans-serif" font-size="12"><rect width="{W}" height="{H}" fill="#fff"/>',
         f'<text x="{L}" y="26" font-size="15" font-weight="bold" fill="#111827">Fund exchange rate against the ECB reference rate, basis points</text>']
    for v in range(lo, hi + 1, 40):
        o.append(f'<line x1="{L}" y1="{fy(v):.1f}" x2="{W-R}" y2="{fy(v):.1f}" stroke="{"#9ca3af" if v == 0 else "#e5e7eb"}"/><text x="{L-6}" y="{fy(v)+4:.1f}" text-anchor="end" fill="#374151">{v}</text>')
    for v in (-50, 50):
        o.append(f'<line x1="{L}" y1="{fy(v):.1f}" x2="{W-R}" y2="{fy(v):.1f}" stroke="#b45309" stroke-dasharray="4 4"/>')
    colors = ["#0f766e", "#1e3a8a"]
    for i, c in enumerate(curs):
        x0 = L + i * gw + gw * 0.14
        for k, p in enumerate(periods):
            v = val.get((p, c))
            if v is None:
                continue
            y1, y2 = fy(max(v, 0)), fy(min(v, 0))
            o.append(f'<rect x="{x0 + k*bw:.1f}" y="{y1:.1f}" width="{bw-2:.1f}" height="{max(y2-y1, 1):.1f}" fill="{colors[k]}"/>')
        o.append(f'<text x="{L + i*gw + gw/2:.1f}" y="{H-B+16}" text-anchor="middle" fill="#111827">{c}</text>')
    for k, p in enumerate(periods):
        o.append(f'<rect x="{W-300 + k*140}" y="34" width="12" height="12" fill="{colors[k]}"/><text x="{W-284 + k*140}" y="44">{p}</text>')
    o.append(f'<text x="{L}" y="{H-14}" fill="#374151">Dashed lines: the 50 bp review band. Same rate in every fund for each currency and date.</text></svg>')
    open(path, "w").write("\n".join(o))


def dump(con, sql, path):
    cur = con.execute(sql); cols = [d[0] for d in cur.description]
    with open(path, "w", newline="") as fh:
        w = csv.writer(fh); w.writerow(cols); w.writerows(cur.fetchall())


def main():
    os.makedirs(OUT, exist_ok=True)
    inp = pl.read_inputs(DATA)
    con = build(inp)
    checks = pl.run_checks(con); issues = pl.issue_counts(con); rejects = pl.reject_counts(con)
    ind = independent_currency_totals(inp)
    sql_t = {(a, c): v for a, c, v in con.execute("SELECT accession, currency, value_usd FROM mart_currency_exposure")}
    max_diff = max(abs(sql_t[k] - ind[k]) for k in ind)
    fx = con.execute("SELECT period, cur_cd, AVG(dev_vs_ecb_bp), COUNT(*) FROM fx_findings GROUP BY 1, 2 ORDER BY 1, 2").fetchall()
    fx_rows = con.execute("SELECT period, dev_vs_ecb_bp FROM fx_findings").fetchall()
    by_period = {}
    for p, d in fx_rows:
        by_period.setdefault(p, []).append(abs(d))
    svg_fx(f"{OUT}/fx_vs_ecb.svg", [(p, c, v) for p, c, v, n in fx])

    # injected faults on a copy of the real inputs
    finp, expected = faults(inp)
    fcon = build(finp)
    got = {}
    for k in expected:
        kind, name = k.split(":", 1)
        if kind == "issue":
            got[k] = pl.issue_counts(fcon).get(name, 0) - issues.get(name, 0)
        elif kind == "reject":
            got[k] = pl.reject_counts(fcon).get(name, 0) - rejects.get(name, 0)
        else:
            acc = finp["funds"][0]["accession"]
            got[k] = fcon.execute("SELECT COUNT(*) FROM dq_issues WHERE check_name = 'fx_outside_band' AND accession = ? AND detail LIKE ?", (acc, f"% {name} %")).fetchone()[0] - \
                con.execute("SELECT COUNT(*) FROM dq_issues WHERE check_name = 'fx_outside_band' AND accession = ? AND detail LIKE ?", (acc, f"% {name} %")).fetchone()[0]

    rec = [dict(zip(("series", "period", "holdings", "holdings_pct_filed", "holdings_pct_recomputed"), r)) for r in
           con.execute("SELECT series_name, period, holdings, holdings_pct, holdings_pct_recomputed FROM mart_fund_reconciliation ORDER BY 1, 2")]
    q = lambda s: con.execute(s).fetchone()[0]
    summary = dict(
        filings=q("SELECT COUNT(*) FROM stg_fund"), funds=q("SELECT COUNT(DISTINCT series_name) FROM stg_fund"),
        holdings_raw=q("SELECT COUNT(*) FROM raw_holdings"), holdings_staged=q("SELECT COUNT(*) FROM stg_holdings"), rejects=rejects,
        pipeline_checks=checks, data_quality_findings=issues,
        lei=dict(holdings_with_lei=q("SELECT COUNT(*) FROM stg_holdings WHERE lei IS NOT NULL"), distinct=q("SELECT COUNT(DISTINCT lei) FROM stg_holdings"),
                 checksum_valid=q("SELECT COUNT(DISTINCT lei) FROM stg_holdings WHERE LEI_OK(lei)"), found_in_gleif=q("SELECT COUNT(DISTINCT h.lei) FROM stg_holdings h JOIN raw_lei USING (lei)"),
                 lapsed_registrations=q("SELECT COUNT(DISTINCT h.lei) FROM stg_holdings h JOIN raw_lei l USING (lei) WHERE l.registration_status <> 'ISSUED'")),
        isin=dict(holdings_with_isin=q("SELECT COUNT(*) FROM stg_holdings WHERE isin IS NOT NULL"), check_digit_valid=q("SELECT COUNT(*) FROM stg_holdings WHERE ISIN_OK(isin)")),
        pct_of_net_assets_reproduced=q("SELECT COUNT(*) FROM stg_holdings h JOIN stg_fund f USING (accession) WHERE ABS(h.pct_val - h.val_usd / f.net_assets * 100) <= 1e-4"),
        fx=dict(filing_currency_rates_compared=len(fx_rows), outside_50bp=sum(1 for _, d in fx_rows if abs(d) > 50),
                median_abs_bp={p: round(sorted(v)[len(v) // 2], 1) for p, v in by_period.items()}, max_abs_bp={p: round(max(v), 1) for p, v in by_period.items()},
                same_rate_in_every_fund=issues.get("fund_rate_differs_across_funds", 0) == 0, currencies_without_ecb_rate=sorted({r[0] for r in con.execute("SELECT detail FROM dq_issues WHERE check_name = 'no_reference_rate'")})),
        independent_check_max_abs_diff_usd=max_diff,
        position_changes=dict(con.execute("SELECT change, COUNT(*) FROM mart_position_changes GROUP BY 1").fetchall()),
        fund_reconciliation=rec,
        injected_faults=dict(expected=expected, detected=got, all_detected=all(got[k] == expected[k] for k in expected)),
        note="Real public data: SEC N-PORT-P filings of four Oakmark funds (31 Mar and 30 Jun 2026), GLEIF LEI records, ECB euro reference rates.")
    json.dump(summary, open(f"{OUT}/summary.json", "w"), indent=2, default=str)
    dump(con, "SELECT check_name, accession, holding_no, detail FROM dq_issues ORDER BY 1, 2, 3", f"{OUT}/data_quality_findings.csv")
    dump(con, "SELECT accession, period, cur_cd AS currency, holdings, fund_rate, ecb_rate, ROUND(dev_vs_ecb_bp, 2) AS dev_bp FROM fx_findings ORDER BY 2, 3, 1", f"{OUT}/fx_vs_ecb.csv")
    dump(con, "SELECT series_name, period, currency, holdings, ROUND(value_usd, 2) AS value_usd, ROUND(value_eur, 2) AS value_eur, ROUND(pct_net_assets, 4) AS pct_net_assets, accession, source_holdings FROM mart_currency_exposure ORDER BY 1, 2, 5 DESC", f"{OUT}/currency_exposure.csv")
    dump(con, "SELECT * FROM mart_position_changes ORDER BY series_name, change, name", f"{OUT}/position_changes.csv")
    dump(con, "SELECT source_id, kind, url, sha256 FROM source_files", f"{OUT}/lineage_sources.csv")
    L = summary["lei"]; fxs = summary["fx"]
    rep = ["# Results", "",
           f"{summary['filings']} N-PORT filings ({summary['funds']} funds, two quarter ends), {summary['holdings_raw']} holdings; {summary['holdings_staged']} staged, rejects: {rejects or 'none'}.",
           f"Pipeline checks failing: {sum(1 for v in checks.values() if v)} of {len(checks)}. SQL currency totals against an independent Python sum: max difference {max_diff:.2e} USD.",
           f"Percentage of net assets reproduced from value / net assets for {summary['pct_of_net_assets_reproduced']} of {summary['holdings_staged']} holdings.",
           f"LEIs: {L['distinct']} distinct, {L['checksum_valid']} with a valid ISO 17442 check digit, {L['found_in_gleif']} found in GLEIF, {L['lapsed_registrations']} with a lapsed registration. ISINs: {summary['isin']['check_digit_valid']} of {summary['isin']['holdings_with_isin']} valid.",
           f"Exchange rates: {fxs['filing_currency_rates_compared']} filing-currency rates compared with the ECB reference; {fxs['outside_50bp']} outside 50 bp; median absolute difference {fxs['median_abs_bp']}; maximum {fxs['max_abs_bp']}. Same rate in every fund for each currency and date: {fxs['same_rate_in_every_fund']}. No ECB rate for: {', '.join(fxs['currencies_without_ecb_rate']) or 'none'}.",
           f"Injected faults detected with the right check: {summary['injected_faults']['all_detected']} {summary['injected_faults']['detected']}.",
           "", "## Data-quality findings on the real filings", "", "| check | rows |", "|---|---|"]
    rep += [f"| {k} | {v} |" for k, v in issues.items()]
    rep += ["", "## Holdings against net assets", "", "| fund | period | holdings | % of net assets (filed) | recomputed |", "|---|---|---|---|---|"]
    rep += [f"| {r['series']} | {r['period']} | {r['holdings']} | {r['holdings_pct_filed']:.3f} | {r['holdings_pct_recomputed']:.3f} |" for r in rec]
    open(f"{OUT}/REPORT.md", "w").write("\n".join(rep) + "\n")
    man = {"generated_utc": datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0).isoformat(), "python": platform.python_version(),
           "inputs": {s["source_id"]: s["sha256"] for s in inp["sources"]},
           "results": {fn: hashlib.sha256(open(f"{OUT}/{fn}", "rb").read()).hexdigest() for fn in sorted(os.listdir(OUT)) if fn != "manifest.json"}}
    json.dump(man, open(f"{OUT}/manifest.json", "w"), indent=2)
    print(open(f"{OUT}/REPORT.md").read())


if __name__ == "__main__":
    main()
