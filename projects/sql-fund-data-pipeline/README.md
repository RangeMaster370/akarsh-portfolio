# SQL fund data pipeline

A small SQL data pipeline in SQLite and Python: raw CSV text, staging with typed rows and a reject table, marts built with SQL window functions, and automated data-quality checks. Built October 2026 as a practice project (reject rules for prices and strict number parsing added November 2026) on synthetic fund prices and trades (fixed seed). It uses no real fund, client or employer data.

## What it does
- `sql/01_schema.sql` raw tables and dimensions, `sql/02_staging.sql` typing, rule-by-rule rejects and staged trades, `sql/03_marts.sql` end-of-day positions, fund value, time-weighted daily return, cumulative index and drawdown (window functions: `SUM OVER`, `LAG`, running `MAX`).
- Price rows are validated too: missing value, not a number, non-positive close, unknown security, exact repeat (first row kept) and conflicting closes for the same security and day (all rejected; the pipeline does not pick one).
- Ten trade rules: missing value, duplicate id, invalid side, not a number, non-positive quantity, non-positive price, unknown security or fund, not a business day, no price for that security and day, price more than 5 % from the close. Numbers are parsed strictly (`12abc` and `1e5` are rejected, not cast).
- Every raw price and trade row ends up either staged or in `rejects`, which stores the raw row id for tracing.
- Nine SQL quality checks (negative positions, duplicate trade ids, duplicate price keys, missing prices, orphans, trades without a price, row accounting for prices and for trades, drawdown sign). A build is publishable only when all of them return zero.

## Results (from `results/summary.json`)
- Clean load: 1500 price rows and 900 trades, 0 rejected, 0 failed checks, publishable.
- Faulty load: 15 faulty rows injected across 14 fault types (9 trade, 5 price); each is rejected with its own reason and nothing else is rejected.
- A conflicting close leaves one security-day without a price; the missing-price check fails and the faulty build is marked not publishable.
- The SQL marts match an independent NumPy calculation (max absolute difference 0 in fund value and daily return on this run; the test tolerance is 1e-6).
- Three funds over 250 business days: total return -4.67%, -1.62%, 0.45%; these come from random synthetic prices and mean nothing about real funds.

## Not done
No cloud database, no Databricks or Azure, no scheduler, no incremental loads, no real market data, no cash or currency handling (holdings value only, one currency).

## Run
```
pip install -r requirements.txt
python3 -m pytest -q tests
python3 src/run_all.py
```
