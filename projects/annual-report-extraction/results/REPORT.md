# Results

6 10-K filings, 27 fields, scored against each filer's XBRL facts for the same filing.

| split | reference values | answered | correct | wrong | accuracy | precision when answered |
|---|---|---|---|---|---|---|
| development (Apple, Coca-Cola, JPMorgan) | 190 | 190 | 190 | 0 | 1.0 | 1.0 |
| held-out (Microsoft, Goldman Sachs, Visa) | 171 | 133 | 133 | 0 | 0.778 | 1.0 |
| held-out, first 9 fields | 61 | 58 | 58 | 0 | 0.951 | 1.0 |
| held-out, 18 added fields | 110 | 75 | 75 | 0 | 0.682 | 1.0 |

Wrong values returned: 0. Accounting identity checks passed: 39 of 39.

## Held-out misses (the label the frozen rules did not cover)

| company | field | label in the filing | years |
|---|---|---|---|
| Goldman Sachs | capex | Purchase of property, leasehold improvements and equipment | 2023, 2024, 2025 |
| Goldman Sachs | diluted_shares | Diluted | 2023, 2024, 2025 |
| Goldman Sachs | dividends_paid | Dividends and dividend equivalents paid on common stock, preferred stock and share-based awards | 2023, 2024, 2025 |
| Goldman Sachs | income_tax | Provision for taxes | 2023, 2024, 2025 |
| Goldman Sachs | pretax_income | Pre-tax earnings | 2023, 2024, 2025 |
| Microsoft | dividends_paid | Common stock cash dividends paid | 2024, 2025, 2026 |
| Microsoft | financing_cash_flow | Net cash used in financing | 2024, 2025, 2026 |
| Microsoft | investing_cash_flow | Net cash used in investing | 2024, 2025, 2026 |
| Microsoft | operating_cash_flow | Net cash from operations | 2024, 2025, 2026 |
| Visa | capex | Purchases of property, equipment and technology | 2023, 2024, 2025 |
| Visa | income_tax | Income tax provision | 2023, 2024, 2025 |
| Visa | retained_earnings | Accumulated income | 2024, 2025 |
| Visa | share_repurchases | Repurchases of class A common stock | 2023, 2024, 2025 |
