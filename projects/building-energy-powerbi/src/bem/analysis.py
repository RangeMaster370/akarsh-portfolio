"""Findings reported in README and the portfolio, computed from the star schema (not from Power BI)."""
from __future__ import annotations

import duckdb

MIN_COVERAGE = 0.90     # building-year counted only with at least 90 % valid hours
ALWAYS_ON_RATIO = 0.90  # weekend average at least 90 % of the weekday average


def building_years(con: duckdb.DuckDBPyConnection) -> None:
    con.execute(f"""
    create or replace table a_building_year as
    select b.building_key, b.building_id, b.site_id, b.primary_use, b.floor_area_m2, d.year,
           sum(f.kwh) as kwh, sum(f.valid_hours)::double / sum(f.total_hours) as coverage,
           avg(case when f.valid_hours = 24 and d.is_weekend then f.kwh end) as weekend_day_kwh,
           avg(case when f.valid_hours = 24 and not d.is_weekend then f.kwh end) as weekday_day_kwh,
           count(case when f.valid_hours = 24 and d.is_weekend then 1 end) as weekend_days,
           count(case when f.valid_hours = 24 and not d.is_weekend then 1 end) as weekday_days
    from fact_electricity_daily f join dim_date d using (date_key) join dim_building b using (building_key)
    group by all""")


def quality(con) -> dict:
    total = con.execute("select count(*) from src_electricity_hourly").fetchone()[0]
    by = dict(con.execute("select reject_reason, count(*) from stg_rejects group by 1 order by 2 desc").fetchall())
    rejected = sum(by.values())
    return {"hourly_readings": total, "meters": con.execute("select count(distinct building_id) from src_electricity_hourly").fetchone()[0],
            "rejected_hours": rejected, "rejected_share": rejected / total, "rejected_by_rule": by,
            "valid_hours": total - rejected}


def like_for_like_yoy(con) -> dict:
    r = con.execute(f"""
    select count(*), sum(k17), sum(k16) from (
      select building_key, max(case when year = 2017 then kwh end) k17, max(case when year = 2016 then kwh end) k16,
             min(coverage) mc from a_building_year group by building_key) where mc >= {MIN_COVERAGE}""").fetchone()
    return {"buildings": r[0], "kwh_2016": r[2], "kwh_2017": r[1], "change": (r[1] - r[2]) / r[2]}


def eui_by_use(con, year: int = 2017, min_buildings: int = 20) -> list[dict]:
    rows = con.execute(f"""
    select primary_use, count(*) n, median(kwh / floor_area_m2) med, quantile_cont(kwh / floor_area_m2, 0.25) q1,
           quantile_cont(kwh / floor_area_m2, 0.75) q3
    from a_building_year where year = {year} and coverage >= {MIN_COVERAGE} and floor_area_m2 > 0 and kwh > 0
    group by 1 having count(*) >= {min_buildings} order by med desc""").fetchall()
    return [{"primary_use": u, "buildings": n, "median_kwh_m2": m, "q1": a, "q3": b} for u, n, m, a, b in rows]


def always_on(con, year: int = 2017, use: str = "Office") -> dict:
    rows = con.execute(f"""
    select building_id, weekend_day_kwh / weekday_day_kwh as ratio
    from a_building_year where year = {year} and primary_use = '{use}' and coverage >= {MIN_COVERAGE}
      and weekend_days >= 20 and weekday_days >= 50 and weekday_day_kwh > 0 order by ratio desc""").fetchall()
    ratios = [r for _, r in rows]
    flagged = [b for b, r in rows if r >= ALWAYS_ON_RATIO]
    return {"use": use, "year": year, "buildings": len(rows), "flagged": len(flagged),
            "share": len(flagged) / len(rows) if rows else None,
            "median_ratio": sorted(ratios)[len(ratios) // 2] if ratios else None, "ratios": ratios,
            "top_examples": flagged[:5]}
