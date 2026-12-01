-- 04 facts: grain = one building per day / one site per day
create or replace table fact_electricity_daily as
select dd.date_key, b.building_key, b.site_key,
       coalesce(sum(case when h.reject_reason is null then h.kwh_raw end), 0) as kwh,
       count(*) as total_hours,
       sum(case when h.reject_reason is null then 1 else 0 end) as valid_hours,
       sum(case when h.reject_reason = 'missing' then 1 else 0 end) as missing_hours,
       sum(case when h.reject_reason = 'unparseable' then 1 else 0 end) as unparseable_hours,
       sum(case when h.reject_reason = 'negative' then 1 else 0 end) as negative_hours,
       sum(case when h.reject_reason = 'flatline' then 1 else 0 end) as flatline_hours,
       sum(case when h.reject_reason = 'spike' then 1 else 0 end) as spike_hours
from stg_hourly_checked h
join dim_building b using (building_id)
join dim_date dd on dd.date = cast(h.ts as date)
group by dd.date_key, b.building_key, b.site_key;

create or replace table fact_weather_daily as
select dd.date_key, s.site_key,
       avg(w.airTemperature) as mean_temp_c,
       count(w.airTemperature) as temp_hours,
       greatest({BASE_C} - avg(w.airTemperature), 0) as hdd,
       greatest(avg(w.airTemperature) - {BASE_C}, 0) as cdd
from src_weather w
join dim_site s using (site_id)
join dim_date dd on dd.date = cast(w.timestamp as date)
group by dd.date_key, s.site_key
having count(w.airTemperature) > 0;
