-- 02 quality: one flag per data-quality rule on every hourly reading (expects src_electricity_hourly)
create or replace table stg_parsed as
select ts, building_id, raw,
       case when raw = '<missing>' then null else try_cast(raw as double) end as kwh_raw,
       raw = '<missing>' as is_missing,
       raw <> '<missing>' and try_cast(raw as double) is null as is_unparseable,
       coalesce(try_cast(raw as double) < 0, false) as is_negative
from src_electricity_hourly;

-- flat line: the same value for {FLAT_HOURS} or more consecutive hours (gaps-and-islands)
create or replace table stg_flags as
with o as (
  select *, lag(kwh_raw) over (partition by building_id order by ts) as prev from stg_parsed
), r as (
  select *, sum(case when kwh_raw is null or prev is null or kwh_raw <> prev then 1 else 0 end)
              over (partition by building_id order by ts rows unbounded preceding) as run_id
  from o
), l as (
  select *, count(*) over (partition by building_id, run_id) as run_len from r
)
select ts, building_id, raw, kwh_raw, is_missing, is_unparseable, is_negative,
       kwh_raw is not null and run_len >= {FLAT_HOURS} as is_flatline
from l;

-- spike: above {SPIKE_FACTOR} x the building's own 99th percentile of otherwise valid readings
create or replace table stg_p99 as
select building_id, quantile_cont(kwh_raw, 0.99) as p99
from stg_flags where kwh_raw is not null and not is_negative and not is_flatline
group by building_id;

create or replace table stg_hourly_checked as
select f.ts, f.building_id, f.raw, f.kwh_raw,
       case when f.is_missing then 'missing'
            when f.is_unparseable then 'unparseable'
            when f.is_negative then 'negative'
            when f.is_flatline then 'flatline'
            when p.p99 > 0 and f.kwh_raw > {SPIKE_FACTOR} * p.p99 then 'spike'
       end as reject_reason
from stg_flags f left join stg_p99 p using (building_id);

create or replace table stg_rejects as
select ts, building_id, raw, reject_reason from stg_hourly_checked where reject_reason is not null;
