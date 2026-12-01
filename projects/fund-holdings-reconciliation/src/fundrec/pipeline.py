"""Load the raw files into SQLite, stage with rejects, run the checks and build the marts."""
import csv, glob, io, json, os, re, sqlite3
from .ids import lei_ok, isin_ok
from .names import similarity
from .nport import parse

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SQL = os.path.join(ROOT, "sql")
PARAMS = dict(fx_bps=50.0, pct_tol=1e-4, name_min=0.5)   # fx band in basis points, pct tolerance in percentage points
_NUMBER = re.compile(r"-?[0-9]+(\.[0-9]+)?([eE][-+]?[0-9]+)?")


def is_number(x):
    return 1 if isinstance(x, str) and _NUMBER.fullmatch(x.strip()) else 0


def name_sim(name, legal, others_json):
    return similarity(name, [legal] + json.loads(others_json or "[]"))


def connect(path=":memory:"):
    con = sqlite3.connect(path)
    con.create_function("IS_NUMBER", 1, is_number, deterministic=True)
    con.create_function("LEI_OK", 1, lei_ok, deterministic=True)
    con.create_function("ISIN_OK", 1, isin_ok, deterministic=True)
    con.create_function("NAME_SIM", 3, name_sim, deterministic=True)
    return con


def read_inputs(data_dir):
    """Raw inputs as Python rows: funds, holdings, LEI records, FX rows, source files."""
    sources = json.load(open(f"{data_dir}/sources.json"))["files"]
    funds, holdings = [], []
    for s in sources:
        if s["kind"] == "sec_nport":
            f, rows = parse(open(f"{data_dir}/raw/nport/{s['source_id']}.xml", encoding="utf-8").read(), s["source_id"])
            funds.append(f); holdings += rows
    leis = []
    for r in json.load(open(f"{data_dir}/raw/gleif_lei_records.json", encoding="utf-8")):
        a, e = r["attributes"], r["attributes"]["entity"]
        others = [o["name"] for o in e.get("otherNames", [])] + [o["name"] for o in e.get("transliteratedOtherNames", [])]
        leis.append(dict(lei=a["lei"], legal_name=e["legalName"]["name"], other_names=json.dumps(others, ensure_ascii=False),
                         legal_country=e["legalAddress"]["country"], entity_status=e["status"],
                         registration_status=a["registration"]["status"], last_update=a["registration"]["lastUpdateDate"]))
    fx = [dict(rate_date=r["TIME_PERIOD"], currency=r["CURRENCY"], per_eur=r["OBS_VALUE"])
          for r in csv.DictReader(io.StringIO(open(f"{data_dir}/raw/ecb_exr_daily.csv", encoding="utf-8").read()))]
    return dict(sources=sources, funds=funds, holdings=holdings, leis=leis, fx=fx)


def _insert(con, table, rows):
    if rows:
        cols = list(rows[0])
        con.executemany(f"INSERT INTO {table} ({','.join(cols)}) VALUES ({','.join('?' * len(cols))})", [tuple(r[c] for c in cols) for r in rows])


def load(con, inp):
    con.executescript(open(f"{SQL}/01_schema.sql").read())
    _insert(con, "source_files", [{k: s[k] for k in ("source_id", "kind", "url", "sha256")} for s in inp["sources"]])
    _insert(con, "raw_fund", inp["funds"]); _insert(con, "raw_holdings", inp["holdings"])
    _insert(con, "raw_lei", inp["leis"]); _insert(con, "raw_fx", inp["fx"])


def _run(con, name, params):
    """Execute a script statement by statement so named parameters can be bound."""
    for stmt in open(f"{SQL}/{name}").read().split(";\n"):
        body = "\n".join(l for l in stmt.splitlines() if not l.strip().startswith("--")).strip()
        if body:
            con.execute(body, {k: v for k, v in params.items() if ":" + k in body})


def build(con, params=None):
    p = dict(PARAMS, **(params or {}))
    con.executescript(open(f"{SQL}/02_staging.sql").read())
    _run(con, "03_checks.sql", p)
    con.executescript(open(f"{SQL}/04_marts.sql").read())
    con.commit()


CHECKS = {   # pipeline integrity: number of violating rows, 0 = pass
    "holdings_not_all_accounted": "SELECT ABS((SELECT COUNT(*) FROM raw_holdings) - (SELECT COUNT(*) FROM stg_holdings) - (SELECT COUNT(*) FROM rejects WHERE source = 'holdings'))",
    "mart_currency_total_differs_from_staging": "SELECT COUNT(*) FROM (SELECT accession, ABS(SUM(value_usd) - (SELECT SUM(val_usd) FROM stg_holdings h WHERE h.accession = m.accession)) AS d FROM mart_currency_exposure m GROUP BY accession) WHERE d > 0.01",
    "mart_rows_without_lineage": "SELECT COUNT(*) FROM mart_currency_exposure WHERE source_holdings IS NULL OR accession NOT IN (SELECT source_id FROM source_files)",
    "funds_without_source_file": "SELECT COUNT(*) FROM stg_fund WHERE accession NOT IN (SELECT source_id FROM source_files)",
    "holdings_exceed_net_assets_by_over_5pct": "SELECT COUNT(*) FROM mart_fund_reconciliation WHERE holdings_pct_recomputed > 105",
}


def run_checks(con):
    return {k: con.execute(q).fetchone()[0] for k, q in CHECKS.items()}


def issue_counts(con):
    return dict(con.execute("SELECT check_name, COUNT(*) FROM dq_issues GROUP BY 1 ORDER BY 1").fetchall())


def reject_counts(con):
    return dict(con.execute("SELECT source || ':' || reason, COUNT(*) FROM rejects GROUP BY 1 ORDER BY 1").fetchall())
