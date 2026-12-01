import os, sys
import pytest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from src import pipeline as pl
from src.generate import make, to_csv_text
from src.run_all import run, independent_check, PH, TH

def test_clean_load_has_no_rejects_and_all_checks_pass():
    con, r, _, _ = run(False)
    assert r["rejected"] == {} and all(v == 0 for v in r["checks"].values())
    assert r["trade_rows"] == 900

FAULTS = ["trades:duplicate_id", "trades:non_positive_quantity", "trades:unknown_security", "trades:missing_value",
          "trades:price_outside_band", "trades:not_a_business_day", "trades:invalid_side", "trades:not_numeric",
          "trades:non_positive_price", "prices:not_numeric", "prices:non_positive_price", "prices:duplicate_row",
          "prices:conflicting_close", "prices:unknown_security"]

@pytest.fixture(scope="module")
def faulty():
    return run(True)

@pytest.mark.parametrize("key", FAULTS)
def test_each_injected_fault_is_rejected_with_its_own_reason(faulty, key):
    _, r, _, _ = faulty
    assert r["rejected"].get(key) == r["injected"][key]

def test_no_reject_without_an_injected_cause(faulty):
    _, r, _, _ = faulty
    assert set(r["rejected"]) == set(r["injected"])

def test_every_raw_price_is_accounted_for(faulty):
    _, r, _, _ = faulty
    assert r["checks"]["prices_not_all_accounted"] == 0 and r["checks"]["duplicate_price_keys_in_staging"] == 0

def test_conflicting_close_leaves_a_gap_that_blocks_publishing(faulty):
    con, r, _, _ = faulty
    assert r["checks"]["prices_missing_for_calendar"] == 1 and not r["publishable"]

def test_clean_build_is_publishable():
    _, r, _, _ = run(False)
    assert r["publishable"]

@pytest.mark.parametrize("text,ok", [("12", 1), ("12.5", 1), ("-40", 1), ("12abc", 0), ("1e5", 0), (" 12", 0), ("", 0), (None, 0), ("1.2.3", 0), (".5", 0)])
def test_number_rule_is_strict(text, ok):
    assert pl.is_number(text) == ok

def test_trade_on_a_day_without_its_price_is_rejected():
    prices, trades, _ = make(seed=3)
    d, s = trades[0][1], trades[0][3]
    prices = [p for p in prices if not (p[0] == d and p[1] == s)]
    con = pl.connect(); pl.load(con, to_csv_text(PH, prices), to_csv_text(TH, trades)); pl.build(con)
    assert pl.reject_counts(con).get("trades:no_price_for_day", 0) >= 1
    assert pl.run_checks(con)["staged_trades_without_price"] == 0

def test_every_raw_trade_is_accounted_for(faulty):
    _, r, _, _ = faulty
    assert r["checks"]["trades_not_all_accounted"] == 0

def test_rejected_rows_do_not_reach_the_marts(faulty):
    con, _, _, _ = faulty
    assert con.execute("SELECT COUNT(*) FROM stg_trades WHERE trade_id LIKE 'TX%'").fetchone()[0] == 0

def test_sql_marts_match_independent_numpy_calculation():
    con, _, prices, trades = run(False)
    wv, wr = independent_check(con, prices, trades)
    assert wv < 1e-6 and wr < 1e-12

def test_rebuild_is_idempotent():
    prices, trades, _ = make(seed=1)
    con = pl.connect()
    out = []
    for _ in range(2):
        pl.load(con, to_csv_text(PH, prices), to_csv_text(TH, trades)); pl.build(con)
        out.append(con.execute("SELECT fund_id, ROUND(SUM(value), 6) FROM mart_fund_daily GROUP BY 1 ORDER BY 1").fetchall())
    assert out[0] == out[1]

def test_negative_position_check_catches_an_oversell():
    prices, trades, _ = make(seed=2)
    trades.append(["TZ001", trades[0][1], trades[0][2], trades[0][3], "SELL", "999999", trades[0][6]])
    con = pl.connect(); pl.load(con, to_csv_text(PH, prices), to_csv_text(TH, trades)); pl.build(con)
    assert pl.run_checks(con)["negative_positions"] > 0

def test_drawdown_check_catches_a_corrupted_mart():
    con, _, _, _ = run(False)
    con.execute("UPDATE mart_fund_daily SET drawdown = 0.5 WHERE rowid = 1")
    assert pl.run_checks(con)["drawdown_positive"] == 1

def test_max_drawdown_is_never_positive():
    con, _, _, _ = run(False)
    assert con.execute("SELECT MAX(max_drawdown) FROM mart_fund_performance").fetchone()[0] <= 0
