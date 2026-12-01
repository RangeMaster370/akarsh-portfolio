# Method

## Sources and lineage
Every input file is recorded in `source_files` with its URL and SHA-256 (`data/sources.json`). Raw tables keep values as text exactly as filed, with the filing's accession number and the holding's position in the XML. Mart rows carry the accession and the list of holding numbers they aggregate, so any figure can be rebuilt from raw rows; a test does this for every currency-exposure row.

## Rejects and findings
A row is rejected only when it cannot be used: missing value, non-numeric value or the same holding twice. Everything else stays in use and gets a finding in `dq_issues`, because a lapsed LEI or an unusual exchange rate does not make a reported position wrong. Every raw holding ends up either staged or rejected (checked).

## Checks
- **Identifiers:** LEI check digits per ISO 17442 (ISO 7064 MOD 97-10); ISIN check digits per ISO 6166 (Luhn on the digit-expanded code).
- **GLEIF:** each LEI must exist in GLEIF; registration status other than ISSUED and entity status other than ACTIVE are flagged. Issuer names are compared with the GLEIF legal and other names by token overlap after removing legal forms; below 0.5 is flagged for review. The country of investment is compared with the legal-address country, for information.
- **Percentage of net assets:** the filed value must equal value / net assets × 100 within 0.0001 percentage points.
- **Exchange rates:** the fund's rate (currency per USD) is compared with the ECB cross rate (currency per EUR divided by USD per EUR) on the last ECB business day on or before the period end. Differences above 50 bp are flagged for review. Rates are also compared across the four funds for the same currency and date.

## Marts
Currency exposure converts USD values to EUR at the ECB USD rate for the period end. Position changes match securities by ISIN (else the filer's own identifier) between the two quarter ends. The quantity effect is the change in units valued at the start price; the rest of the value change is price and currency movement.

## Verification
- The currency totals are recomputed in plain Python from the parsed XML and compared with the SQL mart.
- Tests inject one fault of each kind into a copy of the real inputs and check that exactly the matching check fires.
- Tests also check that the rebuild is repeatable and that every input matches its recorded hash.

## Limits
- The 50 bp band and the 0.5 name threshold were set before running and are review thresholds, not error definitions.
- The name check produced three false positives (abbreviations and transliteration), so it needs human review or better normalisation.
- N-PORT values are the fund's own valuations; without a price source they are not independently verified.
- The sample covers one fund family and two dates.

## Next steps
- Add a price source to verify values.
- Extend the run to more fund families.
- Load the data incrementally each quarter.
- Store lineage as its own table if the marts become wider.
