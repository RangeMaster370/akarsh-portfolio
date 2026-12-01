-- 05 checks: each row is one check; pipeline fails if any check fails
create or replace table model_checks as
select 'fact grain unique (date_key, building_key)' as check_name,
       (select count(*) from fact_electricity_daily)::double as expected,
       (select count(*) from (select distinct date_key, building_key from fact_electricity_daily))::double as actual
union all select 'every fact building_key exists in dim_building', 0,
       (select count(*) from fact_electricity_daily f anti join dim_building b using (building_key))
union all select 'every fact date_key exists in dim_date', 0,
       (select count(*) from fact_electricity_daily f anti join dim_date d using (date_key))
union all select 'every fact site_key matches the building''s site', 0,
       (select count(*) from fact_electricity_daily f join dim_building b using (building_key) where f.site_key <> b.site_key)
union all select 'hourly readings in = hours in fact',
       (select count(*) from src_electricity_hourly), (select sum(total_hours) from fact_electricity_daily)
union all select 'valid kWh in staging = kWh in fact (difference)',
       0, abs((select sum(kwh_raw) from stg_hourly_checked where reject_reason is null) - (select sum(kwh) from fact_electricity_daily))
union all select 'rejected hours = sum of reason columns',
       (select count(*) from stg_rejects),
       (select sum(missing_hours + unparseable_hours + negative_hours + flatline_hours + spike_hours) from fact_electricity_daily)
union all select 'weather grain unique (date_key, site_key)',
       (select count(*) from fact_weather_daily),
       (select count(*) from (select distinct date_key, site_key from fact_weather_daily))
union all select 'every weather site_key exists in dim_site', 0,
       (select count(*) from fact_weather_daily f anti join dim_site s using (site_key));
