# Method

## Data
Building Data Genome Project 2, files `meters/raw/electricity.csv` (hourly kWh per building), `metadata/metadata.csv`, `weather/weather.csv`. SHA-256 hashes in `results/summary.json`. The raw (not the published "cleaned") meter file is used so that the cleaning is done and documented here.

## Rules (fixed before the full run, `src/bem/pipeline.py`)
Each hourly reading gets at most one reject reason, checked in this order:
1. missing: empty cell;
2. unparseable: text that is not a number;
3. negative: value below 0;
4. flat line: the same value for 24 or more consecutive hours (gaps-and-islands in SQL); catches stuck meters and long zero runs;
5. spike: above 5 x the building's 99th percentile of readings that passed rules 1-4.
Rejected hours do not count towards kWh; they are counted per day and reason in the fact table, so coverage is visible in every report.

## Model
Grain: one building per day and one site per day. The date and site dimensions are shared (conformed) by both facts. Daily weather: mean air temperature, HDD = max(18 - mean, 0), CDD = max(mean - 18, 0).

## Verification
- Unit tests on a hand-made data set with one injected fault per rule (each caught with the right reason; a 23-hour flat line is kept).
- Fault injection on the model checks: changing one fact value or duplicating one fact row makes the matching check fail.
- Measures: `src/bem/reference.py` implements the DAX filter logic in SQL and is tested against hand-calculated values; `results/dax_reference.csv` is the answer key for Power BI.
- Full run: 9 of 9 checks pass.

## Findings
Computed in `src/bem/analysis.py` on building-years with at least 90 % valid hours. Weekend ratio: average daily kWh on complete weekend days divided by complete weekdays (at least 20 weekend and 50 weekday days).

## Not done
- No hourly model in Power BI (daily grain keeps 1.15 M rows instead of 27.7 M).
- No weather-normalised forecast; degree days are shown next to consumption only.
- Timestamps are used as published (no time-zone conversion between sites).
