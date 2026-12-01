# Method

## Reference values
For each filing, the reference is the set of XBRL facts in SEC's companyfacts data whose accession number equals the 10-K's. Each field maps to one or more US GAAP concepts in priority order (for example revenue: RevenuesNetOfInterestExpense, then Revenues, then RevenueFromContractWithCustomerExcludingAssessedTax); the first concept the filer used is taken. Duration facts must cover 330 to 380 days, so quarterly facts are excluded. Only values a reader would find in the primary statements are scored: duration fields for the years the filing reports net income for, balance-sheet fields for the two latest year-ends. That selection does not look at the extractor's output.

## Keeping the answers away from the extractor
Inline XBRL puts concept names, contexts and exact values inside the HTML. `strip.py` deletes the `ix:header` block, scripts, styles and anything styled `display:none`, then keeps only visible text, so tag names and hidden facts never reach the rules. `tests/test_real_filings.py` asserts that no `us-gaap:` or `contextref` text appears in any table the extractor sees.

## Extraction
Each table gets the visible text before it as context. A table is a candidate for a statement when its header names at least two fiscal years; it scores one point per field label it contains, plus three if the heading names the statement ("statements of operations", "balance sheets", "statements of cash flows") and minus three if the heading suggests a summary or segment table. Within the chosen table, labels are normalised (footnote markers and curly quotes removed) and matched against patterns in priority order. Per-share rows are recognised by their decimal values, share counts by their label and size. Values are scaled by the unit in the heading; share counts use a separate share unit when the heading names one. Payments (capital expenditure, dividends, buybacks) are shown as negatives in the statement but tagged as positive amounts in XBRL, so they are returned as positive. A value counts as correct when it is within half a display unit of the reference (half a million for a table in millions) or within 0.005 for EPS.

## Development and held-out rounds
The split was fixed before any rule was written. Round 1 covered nine fields; their rules were frozen (`results/FROZEN_ROUND1_9_FIELDS.sha256`) and run once on the held-out filings. Round 2 added eighteen fields written from the development filings only, frozen again (`results/FROZEN_ROUND2_27_FIELDS.sha256`) and run once on the held-out filings. A test checks that the extraction modules still match the round-2 hashes, so no rule was changed after seeing held-out results.

One correction was made after round 1: the scorer skipped reference values for which the extractor produced no row at all. That hid three Microsoft operating-cash-flow misses, and the round-1 held-out figure was first reported as 58 of 58. The scorer now counts a missing extraction as an abstention, the true figure is 58 of 61, and a unit test guards the case.

## Limits
Three development and three held-out filings, all large US filers with clean statements. Label rules do not generalise to unseen wording, which is the main source of misses. The tolerance accepts rounding to the display unit, so a figure that is off by less than half a unit would still count as correct. XBRL facts are the filer's own tagging; an error in their tagging would count against the extractor.

## Next steps
Use the 38 held-out misses to write round-3 rules and measure them on fresh filings; try the language-model fallback on abstained rows only, with the table check as a guardrail; extend to notes and segment tables, where XBRL facts carry dimensions.
