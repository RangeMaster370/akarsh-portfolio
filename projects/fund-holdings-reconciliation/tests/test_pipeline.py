import copy, hashlib, json, os, sys
import pytest
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(ROOT, "src"))
from fundrec import pipeline as pl
from fundrec.ids import lei_ok, isin_ok
from fundrec.names import similarity
from fundrec.inject import faults
from run_all import build, independent_currency_totals

DATA = os.path.join(ROOT, "data")


@pytest.fixture(scope="module")
def inp():
    return pl.read_inputs(DATA)


@pytest.fixture(scope="module")
def con(inp):
    return build(inp)


def test_inputs_match_their_recorded_sha256():
    for s in json.load(open(f"{DATA}/sources.json"))["files"]:
        path = {"sec_nport": f"{DATA}/raw/nport/{s['source_id']}.xml", "gleif_lei_records": f"{DATA}/raw/gleif_lei_records.json", "ecb_exr": f"{DATA}/raw/ecb_exr_daily.csv"}[s["kind"]]
        assert hashlib.sha256(open(path, "rb").read()).hexdigest() == s["sha256"]


@pytest.mark.parametrize("lei,ok", [("213800ZVIELEA55JMJ32", 1), ("213800ZVIELEA55JMJ33", 0), ("213800ZVIELEA55JMJ3", 0), ("N/A", 0), (None, 0)])
def test_lei_check_digits(lei, ok):
    assert lei_ok(lei) == ok


@pytest.mark.parametrize("isin,ok", [("US0378331005", 1), ("GB0002374006", 1), ("US0378331006", 0), ("US037833100", 0)])
def test_isin_check_digits(isin, ok):
    assert isin_ok(isin) == ok


def test_name_similarity_ignores_legal_forms_and_case():
    assert similarity("Diageo PLC", ["DIAGEO PLC"]) == 1.0
    assert similarity("Bayer AG", ["Siemens Aktiengesellschaft"]) == 0.0


def test_every_holding_is_parsed(inp):
    for s in [s for s in json.load(open(f"{DATA}/sources.json"))["files"] if s["kind"] == "sec_nport"]:
        n = open(f"{DATA}/raw/nport/{s['source_id']}.xml", encoding="utf-8").read().count("<invstOrSec>")
        assert n == sum(1 for h in inp["holdings"] if h["accession"] == s["source_id"])


def test_pipeline_checks_pass_on_the_real_data(con):
    assert all(v == 0 for v in pl.run_checks(con).values())


def test_filed_percentages_reproduce_from_value_and_net_assets(con):
    assert pl.issue_counts(con).get("pct_of_net_assets_mismatch", 0) == 0


def test_sql_mart_matches_an_independent_python_sum(con, inp):
    ind = independent_currency_totals(inp)
    for a, c, v in con.execute("SELECT accession, currency, value_usd FROM mart_currency_exposure"):
        assert v == pytest.approx(ind[(a, c)], rel=1e-12)


def test_lineage_rebuilds_every_mart_row_from_raw_rows(con):
    for acc, cur, val, src in con.execute("SELECT accession, currency, value_usd, source_holdings FROM mart_currency_exposure"):
        ids = [int(x) for x in src.split(",")]
        raw = con.execute(f"SELECT SUM(CAST(val_usd AS REAL)) FROM raw_holdings WHERE accession = ? AND holding_no IN ({','.join('?' * len(ids))})", (acc, *ids)).fetchone()[0]
        assert raw == pytest.approx(val, rel=1e-12)


def test_same_currency_and_date_carry_one_rate_across_funds(con):
    assert pl.issue_counts(con).get("fund_rate_differs_across_funds", 0) == 0


def test_ecb_rate_falls_back_to_the_last_day_before_period_end(inp):
    x = copy.deepcopy(inp)
    x["fx"] = [r for r in x["fx"] if r["rate_date"] != "2026-06-30"]
    c = build(x)
    dates = {d for (d,) in c.execute("SELECT DISTINCT ecb_date FROM fx_compare WHERE period = '2026-06-30' AND cur_cd <> 'CLP'")}   # the ECB publishes no CLP rate
    assert dates == {"2026-06-29"}


@pytest.fixture(scope="module")
def faulty(inp, con):
    finp, expected = faults(inp)
    return finp, expected, build(finp)


@pytest.mark.parametrize("key", ["issue:lei_checksum", "issue:isin_check_digit", "issue:pct_of_net_assets_mismatch",
                                 "reject:holdings:not_numeric", "reject:holdings:duplicate_holding"])
def test_each_injected_fault_is_caught_by_its_own_check(key, faulty, con):
    finp, expected, fcon = faulty
    kind, name = key.split(":", 1)
    if kind == "issue":
        got = pl.issue_counts(fcon).get(name, 0) - pl.issue_counts(con).get(name, 0)
    else:
        got = pl.reject_counts(fcon).get(name, 0) - pl.reject_counts(con).get(name, 0)
    assert got == expected[key]


def test_a_wrong_exchange_rate_is_flagged(faulty, con):
    finp, expected, fcon = faulty
    cur = [k for k in expected if k.startswith("fx:")][0][3:]
    acc = finp["funds"][0]["accession"]
    q = "SELECT COUNT(*) FROM dq_issues WHERE check_name = 'fx_outside_band' AND accession = ? AND detail LIKE ?"
    assert fcon.execute(q, (acc, f"% {cur} %")).fetchone()[0] == 1 and con.execute(q, (acc, f"% {cur} %")).fetchone()[0] == 0


def test_injected_faults_leave_every_raw_row_accounted_for(faulty):
    assert pl.run_checks(faulty[2])["holdings_not_all_accounted"] == 0


def test_rebuild_is_repeatable(inp):
    a = build(inp).execute("SELECT accession, currency, ROUND(value_usd, 4) FROM mart_currency_exposure ORDER BY 1, 2").fetchall()
    b = build(inp).execute("SELECT accession, currency, ROUND(value_usd, 4) FROM mart_currency_exposure ORDER BY 1, 2").fetchall()
    assert a == b
