# Load the model in Power BI in the browser (Microsoft Fabric)

Needs a Fabric workspace (the Fabric trial works). About 30-45 minutes.

1. **Workspace:** app.powerbi.com → Workspaces → New workspace (Fabric trial capacity).
2. **Lakehouse:** New item → Lakehouse, name `bem_lakehouse`.
3. **Upload:** Files → Upload → Upload files → the five files from `model/` (`*.parquet`).
4. **Tables:** for each file: `…` → Load to Tables → New table, keep the file name as table name.
5. **Semantic model:** in the lakehouse: New semantic model, name `Building Energy`, select the five tables.
6. **Relationships:** Open data model → drag the five relationships listed in `MODEL.md` (many-to-one, single direction).
7. **Date table:** select dim_date → Mark as date table → column `date`.
8. **Measures:** select fact_electricity_daily → New measure → paste each measure from `measures.dax` (weather measures on fact_weather_daily).
9. **Check:** new report → a table visual with the measures and the filters of each context in `results/dax_reference.csv`; all values must match (rounding to 1 decimal is fine). Note the result in `results/powerbi_check.md`.
10. **Report:** build the pages in `REPORT_SPEC.md`, then export PDF or screenshots to `results/powerbi/`.
