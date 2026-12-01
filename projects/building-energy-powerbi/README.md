# Building energy reporting with a Power BI star schema

Hourly electricity readings from 1,578 non-residential buildings on 19 sites (Building Data Genome Project 2, 2016-2017) turned into a tested star schema and a Power BI semantic model with DAX measures.

## What it does
1. **Load** the raw meter file (27,684,432 hourly readings) from wide to long format in DuckDB.
2. **Data-quality rules** on every reading, each reject stored with its reason: missing, unparseable, negative, flat line (same value for 24 h or more), spike (more than 5 x the building's 99th percentile).
3. **Star schema** in SQL: `fact_electricity_daily` (building x day), `fact_weather_daily` (site x day, heating and cooling degree days, base 18 °C), and the dimensions `dim_building`, `dim_site`, `dim_date`.
4. **Checks**: grain, keys and reconciliation from raw readings to the fact table (9 checks).
5. **Semantic model**: relationships and 13 DAX measures (`powerbi/`), with an answer key of 91 expected values (7 filter contexts) from a separate SQL implementation.
6. **Findings** from the model (below).

## Results (`results/summary.json`)
| | |
|---|---|
| Hourly readings | 27,684,432 (1,578 meters x 17,544 h) |
| Rejected by the rules | 4,262,818 (15.4 %): flat line 2,950,341, missing 1,312,095, spike 382, negative 0, unparseable 0 |
| Fact rows | 1,153,518 building-days; 13,869 site-days of weather |
| Model checks | 9 of 9 passed; kWh difference raw to fact 0.0016 kWh on 3.53 billion kWh (floating-point summation order) |
| Like-for-like change 2017 vs 2016 | -3.4 % across 902 buildings with at least 90 % valid hours in both years |
| Median electricity use 2017 | public services 137, entertainment 136, education 128, office 124, lodging 86, parking 14 kWh per m² |
| Weekend use | 54 of 243 offices (22 %) use at least 90 % of their weekday electricity at weekends (median ratio 0.82): candidates for checking HVAC and lighting schedules |

## Run
```bash
pip install -r requirements.txt
python data/fetch_bdg2.py      # about 194 MB into data/raw
python src/run_all.py          # about 1 minute; writes model/*.parquet and results/
pytest -q                      # 13 tests
```
Load the model in Power BI in the browser: `powerbi/SETUP_FABRIC.md`.

## Limits
- Public data from 19 sites in North America and Europe; not data from any employer.
- The flat-line rule also removes real constant consumption (for example a meter reporting a fixed value). 24 h was chosen before looking at results; see `docs/METHOD.md`.
- The DAX measures are written for this model; their values in Power BI are compared with `results/dax_reference.csv` after loading (`results/powerbi_check.md`).

Data: Miller, C. et al. (2020), The Building Data Genome Project 2, Scientific Data 7, 368. Repository licence CC BY-SA 4.0; derived files in `model/` are shared under the same licence.
