"""Synthetic fund data: prices and trades as CSV text, with optional injected faults."""
import csv, io
import numpy as np

SECURITIES = [("SEC1", "Alpha Equity", "EUR"), ("SEC2", "Beta Equity", "EUR"), ("SEC3", "Gamma Bond", "EUR"),
              ("SEC4", "Delta Equity", "EUR"), ("SEC5", "Epsilon Bond", "EUR"), ("SEC6", "Zeta Equity", "EUR")]
FUNDS = [("F1", "Growth Fund"), ("F2", "Balanced Fund"), ("F3", "Income Fund")]

def business_days(n, start="2025-01-01"):
    d = np.datetime64(start); out = []
    while len(out) < n:
        if np.is_busday(d): out.append(str(d))
        d += np.timedelta64(1, "D")
    return out

def make(seed=0, n_days=250, n_trades=900, faults=False):
    rng = np.random.default_rng(seed)
    days = business_days(n_days)
    prices = {}
    for i, (sid, _, _) in enumerate(SECURITIES):
        vol = 0.012 if "Equity" in SECURITIES[i][1] else 0.003
        r = rng.normal(0.0002, vol, n_days)
        prices[sid] = np.round(100 * np.exp(np.cumsum(r)), 4)
    price_rows = [[days[t], sid, f"{prices[sid][t]:.4f}"] for sid in prices for t in range(n_days)]
    hold = {(f, s): 0.0 for f, _ in FUNDS for s, _, _ in SECURITIES}
    trades = []
    ts = sorted(rng.choice(n_days, n_trades, replace=True))
    for k, t in enumerate(ts):
        f = FUNDS[rng.integers(len(FUNDS))][0]; s = SECURITIES[rng.integers(len(SECURITIES))][0]
        h = hold[(f, s)]
        if h > 50 and rng.random() < 0.4:
            side, q = "SELL", float(rng.integers(10, int(h * 0.6) + 11) // 1)
            q = min(q, h)
        else:
            side, q = "BUY", float(rng.integers(10, 200))
        hold[(f, s)] += q if side == "BUY" else -q
        trades.append([f"T{k:05d}", days[t], f, s, side, f"{q:.0f}", f"{prices[s][t] * (1 + rng.normal(0, 0.001)):.4f}"])
    injected = {}   # 'source:reason' -> number of raw rows that must be rejected for it
    if faults:
        # trade faults: one per rule, applied to copies so the clean rows stay valid
        trades.append(list(trades[5]))                                  # duplicate trade id
        injected["trades:duplicate_id"] = 1
        bad = list(trades[10]); bad[0] = "TX001"; bad[5] = "-40"; trades.append(bad); injected["trades:non_positive_quantity"] = 1
        bad = list(trades[11]); bad[0] = "TX002"; bad[3] = "SEC99"; trades.append(bad); injected["trades:unknown_security"] = 1
        bad = list(trades[12]); bad[0] = "TX003"; bad[2] = ""; trades.append(bad); injected["trades:missing_value"] = 1
        bad = list(trades[13]); bad[0] = "TX004"; bad[6] = f"{float(bad[6]) * 1.5:.4f}"; trades.append(bad); injected["trades:price_outside_band"] = 1
        bad = list(trades[14]); bad[0] = "TX005"; bad[1] = "2025-03-01"; trades.append(bad); injected["trades:not_a_business_day"] = 1
        bad = list(trades[15]); bad[0] = "TX006"; bad[4] = "HOLD"; trades.append(bad); injected["trades:invalid_side"] = 1
        bad = list(trades[16]); bad[0] = "TX007"; bad[5] = "12abc"; trades.append(bad); injected["trades:not_numeric"] = 1
        bad = list(trades[17]); bad[0] = "TX008"; bad[6] = "0"; trades.append(bad); injected["trades:non_positive_price"] = 1
        # price faults; keys are chosen on security-days without trades so clean trades keep their price
        traded = {(t[1], t[3]) for t in trades}
        free = [r for r in price_rows if (r[0], r[1]) not in traded]
        r0, r1, r2, r3, r4 = free[0], free[1], free[2], free[3], free[4]
        price_rows.append([r0[0], r0[1], r0[2] + "x"]);              injected["prices:not_numeric"] = 1
        price_rows.append([r1[0], r1[1], "-" + r1[2]]);              injected["prices:non_positive_price"] = 1
        price_rows.append(list(r2));                                 injected["prices:duplicate_row"] = 1
        price_rows.append([r3[0], r3[1], f"{float(r3[2]) * 1.01:.4f}"]); injected["prices:conflicting_close"] = 2   # both closes rejected
        price_rows.append([r4[0], "SEC99", r4[2]]);                  injected["prices:unknown_security"] = 1
    return price_rows, trades, injected

def to_csv_text(header, rows):
    b = io.StringIO(); w = csv.writer(b); w.writerow(header); w.writerows(rows); return b.getvalue()
