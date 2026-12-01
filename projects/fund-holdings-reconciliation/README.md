# Fund holdings reconciliation on SEC, GLEIF and ECB data

A SQL data pipeline on real public data. It loads the quarterly portfolio holdings that four Oakmark funds filed with the SEC (Form N-PORT, 31 March and 30 June 2026). It checks every holding against two reference sources: the GLEIF register of Legal Entity Identifiers and the ECB euro reference exchange rates. It then builds currency-exposure and position-change marts whose rows trace back to the filed holdings and to the SHA-256 of each source file. Built November 2026.

## Data
- 8 N-PORT-P filings from SEC EDGAR (Harris Associates Investment Trust): Oakmark International, Global, International Small Cap and Global Select, two quarter ends each. 411 holdings.
- GLEIF LEI records for the 152 LEIs in those holdings (api.gleif.org).
- ECB daily euro reference rates for the 18 currencies involved, 20 March to 10 July 2026 (data-api.ecb.europa.eu).

The files are in `data/raw/` with their URLs and hashes in `data/sources.json`; `python3 data/fetch.py` downloads them again.

## Layers
`sql/01_schema.sql` raw tables (text exactly as filed), a source-file table and two outcome tables: `rejects` for rows that cannot be used and `dq_issues` for rows that are used but carry a finding. `sql/02_staging.sql` types the rows and rejects missing, non-numeric and duplicate holdings. `sql/03_checks.sql` runs the reference checks. `sql/04_marts.sql` builds the holdings-to-net-assets reconciliation, currency exposure in USD and EUR with the list of source holdings behind every figure, and quarter-on-quarter position changes split into quantity and price/currency effects.

## Results (from `results/summary.json`)
- 411 of 411 holdings staged, no rejects. Five pipeline checks pass (row accounting, mart totals against staging, lineage present, every fund tied to a source file, holdings not above net assets).
- The SQL currency totals match an independent Python sum of the parsed XML within 2e-6 USD; every mart row can be rebuilt from the raw rows it lists.
- Each holding's percentage of net assets reproduces from value and net assets for all 411.
- 152 distinct LEIs: all have a valid ISO 17442 check digit and all exist in GLEIF; 6 (12 holdings) have a lapsed registration. 403 of 403 ISINs have a valid check digit. 16 equity holdings carry no LEI.
- Exchange rates: the four funds use one identical rate per currency and date. Against the ECB reference, the median absolute difference is 44.9 bp on 31 March and 19.1 bp on 30 June 2026; 15 of 75 filing-currency rates are outside a 50 bp review band, 14 of them on 31 March. The ECB fixes at 14:15 CET and US funds usually value at the London afternoon close, so these are timing differences to review, not errors. The ECB publishes no Chilean peso rate, so 2 holdings have no reference.
- 3 LEI name flags, all false positives on review (Duerr AG against Dürr Aktiengesellschaft, Cooper Cos against The Cooper Companies). 8 holdings report a country of investment that differs from the LEI's legal address (Dutch-incorporated holding companies).
- Six injected faults on a copy of the real data (bad LEI and ISIN check digits, a wrong percentage, a non-numeric value, a duplicate holding, a 2 % wrong exchange rate) are each caught by their own check.

## Not done
No prices or security master, so market values are taken as filed; no cash, derivatives or liabilities beyond what N-PORT lists; no scheduler or warehouse; one fund family and two dates.

## Run
```
python3 -m pytest -q tests
python3 src/run_all.py
```
