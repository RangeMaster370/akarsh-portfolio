-- 01 load: raw BDG2 files into source tables (all values kept as text first)
create or replace table src_electricity_wide as
  select * from read_csv('{RAW}/electricity.csv', all_varchar = true, header = true);
-- empty cells become the marker '<missing>' so UNPIVOT keeps them as rows
create or replace table src_electricity_marked as
  select timestamp, coalesce(columns(* exclude (timestamp)), '<missing>') from src_electricity_wide;
create or replace table src_electricity_hourly as
  select cast(timestamp as timestamp) as ts, building_id, raw
  from (unpivot src_electricity_marked on columns(* exclude (timestamp)) into name building_id value raw);
drop table src_electricity_wide;
drop table src_electricity_marked;
create or replace table src_metadata as select * from read_csv_auto('{RAW}/metadata.csv', header = true);
create or replace table src_weather as select * from read_csv_auto('{RAW}/weather.csv', header = true);
