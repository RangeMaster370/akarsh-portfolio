-- 03 dimensions (conformed: dim_date and dim_site are shared by both fact tables)
create or replace table dim_site as
select row_number() over (order by site_id) as site_key, site_id,
       any_value(timezone) as timezone, count(*) as buildings_in_metadata
from src_metadata group by site_id;

create or replace table dim_building as
select row_number() over (order by m.building_id) as building_key,
       m.building_id, s.site_key, m.site_id,
       coalesce(m.primaryspaceusage, 'Unknown') as primary_use,
       coalesce(m.sub_primaryspaceusage, 'Unknown') as sub_use,
       cast(m.sqm as double) as floor_area_m2,
       try_cast(m.yearbuilt as integer) as year_built
from src_metadata m join dim_site s using (site_id)
where m.electricity = 'Yes';

create or replace table dim_date as
select cast(strftime(d, '%Y%m%d') as integer) as date_key, cast(d as date) as date,
       year(d) as year, quarter(d) as quarter, month(d) as month, strftime(d, '%b') as month_name,
       isodow(d) as weekday_no, strftime(d, '%a') as weekday, isodow(d) >= 6 as is_weekend
from range(date '{DATE_FROM}', date '{DATE_TO}' + interval 1 day, interval 1 day) t(d);
