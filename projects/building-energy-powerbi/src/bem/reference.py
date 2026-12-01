"""Reference values for every DAX measure in powerbi/measures.dax, computed in SQL on the same star schema.

Each function reproduces the DAX filter semantics of the model:
- filters on dim_date, dim_building and dim_site reach fact_electricity_daily through single-direction relationships;
- dim_building does not filter fact_weather_daily (no relationship), dim_site and dim_date do.
These values are the answer key Ak compares with Power BI after loading the model (external check).
"""
from __future__ import annotations

import duckdb

CONTEXTS = [
    {"name": "All dates", "year": None, "primary_use": None, "site_id": None},
    {"name": "Year 2016", "year": 2016, "primary_use": None, "site_id": None},
    {"name": "Year 2017", "year": 2017, "primary_use": None, "site_id": None},
    {"name": "Year 2017, Office", "year": 2017, "primary_use": "Office", "site_id": None},
    {"name": "Year 2017, Education", "year": 2017, "primary_use": "Education", "site_id": None},
    {"name": "Year 2017, site Panther", "year": 2017, "primary_use": None, "site_id": "Panther"},
    {"name": "All dates, Lodging/residential", "year": None, "primary_use": "Lodging/residential", "site_id": None},
]


def _where(year, primary_use, site_id, extra: str = "") -> str:
    w = ["1=1"]
    if year is not None:
        w.append(f"d.year = {int(year)}")
    if primary_use is not None:
        w.append("b.primary_use = '" + primary_use.replace("'", "''") + "'")
    if site_id is not None:
        w.append("s.site_id = '" + site_id.replace("'", "''") + "'")
    if extra:
        w.append(extra)
    return " and ".join(w)


FROM = """fact_electricity_daily f
  join dim_date d using (date_key)
  join dim_building b using (building_key)
  join dim_site s on s.site_key = f.site_key"""


def measures(con: duckdb.DuckDBPyConnection, year=None, primary_use=None, site_id=None) -> dict[str, float | None]:
    q = lambda sql: con.execute(sql).fetchone()[0]  # noqa: E731
    w = _where(year, primary_use, site_id)
    m: dict[str, float | None] = {}
    m["Total kWh"] = q(f"select coalesce(sum(kwh), 0) from {FROM} where {w}")
    valid, total = con.execute(f"select sum(valid_hours), sum(total_hours) from {FROM} where {w}").fetchone()
    m["Data Coverage %"] = (valid / total) if total else None
    m["Rejected Hours"] = (total - valid) if total else None
    # SUMX(FILTER(dim_building, [Total kWh] > 0), floor_area_m2)
    m["Metered Floor Area m2"] = q(f"""select sum(floor_area_m2) from dim_building where building_key in (
        select b.building_key from {FROM} where {w} group by b.building_key having sum(kwh) > 0)""")
    m["EUI kWh per m2"] = (m["Total kWh"] / m["Metered Floor Area m2"]) if m["Metered Floor Area m2"] else None
    # SAMEPERIODLASTYEAR on whole years: the previous calendar year(s) that exist in dim_date
    if year is not None:
        py = q(f"select coalesce(sum(kwh), 0) from {FROM} where {_where(year - 1, primary_use, site_id)}")
        has_py = q(f"select count(*) from dim_date where year = {int(year) - 1}") > 0
    else:  # all dates 2016-2017 shifted back one year: only 2016 exists
        py = q(f"select coalesce(sum(kwh), 0) from {FROM} where {_where(2016, primary_use, site_id)}")
        has_py = True
    m["Total kWh PY"] = py if has_py and py else None
    m["YoY %"] = ((m["Total kWh"] - py) / py) if m["Total kWh PY"] else None
    days, kwh24 = con.execute(f"select count(*), sum(kwh) from {FROM} where {_where(year, primary_use, site_id, 'f.valid_hours = 24')}").fetchone()
    m["Complete Building Days"] = days
    m["Avg kWh per Complete Day"] = (kwh24 / days) if days else None

    def avg_complete(weekend: bool):
        n, k = con.execute(f"select count(*), sum(kwh) from {FROM} where "
                           f"{_where(year, primary_use, site_id, 'f.valid_hours = 24 and d.is_weekend = ' + str(weekend).lower())}").fetchone()
        return (k / n) if n else None
    we, wd = avg_complete(True), avg_complete(False)
    m["Weekend to Weekday Ratio"] = (we / wd) if (we is not None and wd) else None
    # weather fact: dim_building has no relationship to it, so primary_use does not filter it
    ww = ["1=1"] + ([f"d.year = {int(year)}"] if year is not None else []) + ([f"s.site_id = '{site_id}'"] if site_id else [])
    m["Cooling Degree Days"] = q("select sum(cdd) from fact_weather_daily f join dim_date d using (date_key) "
                                 "join dim_site s using (site_key) where " + " and ".join(ww))
    m["Heating Degree Days"] = q("select sum(hdd) from fact_weather_daily f join dim_date d using (date_key) "
                                 "join dim_site s using (site_key) where " + " and ".join(ww))
    return m


def table(con: duckdb.DuckDBPyConnection) -> list[dict]:
    rows = []
    for c in CONTEXTS:
        for k, v in measures(con, c["year"], c["primary_use"], c["site_id"]).items():
            rows.append({"context": c["name"], "measure": k, "expected": v})
    return rows
