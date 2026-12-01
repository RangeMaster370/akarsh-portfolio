# Report pages

## 1 Portfolio overview
- Cards: Total kWh, EUI kWh per m2, YoY %, Data Coverage %.
- Line chart: Total kWh by dim_date[date] (month level), legend dim_date[year].
- Bar chart: EUI kWh per m2 by dim_building[primary_use], sorted descending.
- Slicers: dim_date[year], dim_site[site_id], dim_building[primary_use].

## 2 Building drill-down
- Table: dim_building[building_id], primary_use, floor_area_m2, Total kWh, EUI kWh per m2, Weekend to Weekday Ratio, Data Coverage %; conditional formatting on the ratio (≥ 0.9 highlighted).
- Column chart: Avg kWh per Complete Day by dim_date[weekday] for the selected building.
- Scatter: per site, Total kWh vs Cooling Degree Days by month (details dim_date[month]).

## 3 Data quality
- Stacked column: missing_hours, flatline_hours, spike_hours by dim_date[date] (month).
- Table: sites by Data Coverage %, Rejected Hours.
- Text box: the rules (missing, unparseable, negative, flat line ≥ 24 h, spike > 5 × building p99) and the reconciliation result from `results/model_checks.csv`.
