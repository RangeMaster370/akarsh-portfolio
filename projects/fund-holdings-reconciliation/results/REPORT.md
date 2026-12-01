# Results

8 N-PORT filings (4 funds, two quarter ends), 411 holdings; 411 staged, rejects: none.
Pipeline checks failing: 0 of 5. SQL currency totals against an independent Python sum: max difference 1.91e-06 USD.
Percentage of net assets reproduced from value / net assets for 411 of 411 holdings.
LEIs: 152 distinct, 152 with a valid ISO 17442 check digit, 152 found in GLEIF, 6 with a lapsed registration. ISINs: 403 of 403 valid.
Exchange rates: 75 filing-currency rates compared with the ECB reference; 15 outside 50 bp; median absolute difference {'2026-03-31': 44.9, '2026-06-30': 19.1}; maximum {'2026-03-31': 109.2, '2026-06-30': 52.6}. Same rate in every fund for each currency and date: True. No ECB rate for: CLP.
Injected faults detected with the right check: True {'issue:lei_checksum': 1, 'issue:isin_check_digit': 1, 'issue:pct_of_net_assets_mismatch': 1, 'reject:holdings:not_numeric': 1, 'reject:holdings:duplicate_holding': 1, 'fx:JPY': 1}.

## Data-quality findings on the real filings

| check | rows |
|---|---|
| country_differs_from_lei_legal_address | 8 |
| fx_outside_band | 15 |
| lei_name_mismatch | 3 |
| lei_registration_not_issued | 12 |
| no_lei | 16 |
| no_reference_rate | 2 |

## Holdings against net assets

| fund | period | holdings | % of net assets (filed) | recomputed |
|---|---|---|---|---|
| Oakmark Global Fund | 2026-03-31 | 53 | 99.668 | 99.668 |
| Oakmark Global Fund | 2026-06-30 | 54 | 99.666 | 99.666 |
| Oakmark Global Select Fund | 2026-03-31 | 26 | 99.811 | 99.811 |
| Oakmark Global Select Fund | 2026-06-30 | 26 | 99.732 | 99.732 |
| Oakmark International Fund | 2026-03-31 | 63 | 99.302 | 99.302 |
| Oakmark International Fund | 2026-06-30 | 62 | 99.150 | 99.150 |
| Oakmark International Small Cap Fund | 2026-03-31 | 62 | 99.222 | 99.222 |
| Oakmark International Small Cap Fund | 2026-06-30 | 65 | 99.298 | 99.298 |
