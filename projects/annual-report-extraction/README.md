# Annual-report figure extraction, checked against SEC XBRL

The tool reads the three primary financial statements of a US 10-K annual report and extracts 27 headline figures (revenue, net income, diluted EPS, total assets, operating cash flow, capital expenditure and others), each with a citation to the table row it came from. I then scored every figure against the company's own XBRL facts for the same filing, taken from SEC's companyfacts API. Built November 2026.

Inline-XBRL 10-Ks carry the tagged values inside the HTML, so the extractor could read the answers by mistake. To stop that, the code first removes the hidden XBRL header and all tag markup, and the rules read only the tables a person sees on the page. A test checks that no XBRL markup reaches the extractor for any filing.

## Data
Six real 10-K filings from SEC EDGAR (public documents), split before any rule was written:

- development (rules written from these): Apple FY2026, Coca-Cola FY2025, JPMorgan Chase FY2025
- held-out (run once, after the rules were frozen): Microsoft FY2026, Goldman Sachs FY2025, Visa FY2025

`data/filings.json` lists the accessions, `data/manifest.json` the SHA-256 of each document. `python3 data/fetch_sec.py` downloads them again (set `SEC_USER_AGENT` first, as SEC asks). The documents themselves (38 MB) are not committed; `data/reference/` holds the XBRL facts of each accession.

## Results (from `results/summary.json`)

| | reference values | answered | correct | wrong | accuracy |
|---|---|---|---|---|---|
| development filings | 190 | 190 | 190 | 0 | 1.00 |
| held-out filings | 171 | 133 | 133 | 0 | 0.78 |
| held-out, first 9 fields | 61 | 58 | 58 | 0 | 0.95 |
| held-out, 18 fields added later | 110 | 75 | 75 | 0 | 0.68 |

- No wrong number was returned on any filing. When a label was not covered, the extractor abstained.
- All 38 held-out misses are wording the frozen rules did not know ("Net cash from operations", "Pre-tax earnings", "Provision for taxes", "Purchases of property, equipment and technology"); in every case the right statement table was found and the value was visible in it. `results/REPORT.md` lists them.
- 39 of 39 accounting identity checks (assets equal liabilities plus equity, gross profit equals revenue minus cost, and so on) pass on the extracted values; these work without any answer key.

Six filings is a small sample. The held-out accuracy says how often fixed label rules carry over to a new filer, not how a production system would perform.

## How it works
`strip.py` removes XBRL markup and hidden content and returns visible tables with the text before each one. `parse.py` turns rows into a label and numbers (split parentheses, dashes, dollar signs) and reads fiscal years and the unit ("In millions, except ... shares in thousands") from the heading. `extract.py` picks the primary income statement, balance sheet and cash-flow statement and matches row labels in priority order. `truth.py` selects the reference facts; `evaluate.py` scores them; `consistency.py` checks the identities. `llm.py` is an optional language-model fallback for abstained rows that only accepts an answer whose quoted row label and value are found in the table; it was not run for these results (no API key).

## Not done
No language-model results, no notes or management-discussion text, no segment figures, no non-US filers, no PDF reports. The rules were tuned on three filings; a third round would need fresh filings to measure.

## Run
```
pip install -r requirements.txt
SEC_USER_AGENT="Your Name you@example.com" python3 data/fetch_sec.py
python3 -m pytest -q tests
python3 src/run_all.py
```
