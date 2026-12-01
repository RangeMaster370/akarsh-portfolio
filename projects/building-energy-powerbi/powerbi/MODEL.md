# Semantic model

Star schema with two fact tables that share the date and site dimensions (a constellation).

| Table | Grain | Rows |
|---|---|---|
| fact_electricity_daily | one building per day | 1,153,518 |
| fact_weather_daily | one site per day | 13,869 |
| dim_building | one metered building | 1,578 |
| dim_site | one site | 19 |
| dim_date | one day, 2016-01-01 to 2017-12-31 | 731 |

## Relationships (all many-to-one, single direction, dimension filters fact)

| From (many) | To (one) |
|---|---|
| fact_electricity_daily[date_key] | dim_date[date_key] |
| fact_electricity_daily[building_key] | dim_building[building_key] |
| fact_electricity_daily[site_key] | dim_site[site_key] |
| fact_weather_daily[date_key] | dim_date[date_key] |
| fact_weather_daily[site_key] | dim_site[site_key] |

dim_building has no relationship to fact_weather_daily, so a building-type filter does not change degree days. This is on purpose: weather belongs to the site.

## Settings
- Mark dim_date as date table on dim_date[date].
- Sort dim_date[month_name] by dim_date[month] and dim_date[weekday] by dim_date[weekday_no].
- Hide all key columns and the fact hour columns except in the data-quality page.
- Formats: kWh whole number with thousands separator; percentages 1 decimal; EUI 1 decimal.
