"""Run the SQL steps in order on a DuckDB connection and export the star schema for Power BI."""
from __future__ import annotations

from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[2]
SQL = ROOT / "sql"

# Rule parameters are fixed here and recorded in results/summary.json.
PARAMS = {"FLAT_HOURS": 24, "SPIKE_FACTOR": 5, "BASE_C": 18, "DATE_FROM": "2016-01-01", "DATE_TO": "2017-12-31"}
MODEL_TABLES = ["dim_date", "dim_site", "dim_building", "fact_electricity_daily", "fact_weather_daily"]


def run_sql(con: duckdb.DuckDBPyConnection, name: str, **extra) -> None:
    text = (SQL / name).read_text()
    for k, v in {**PARAMS, **extra}.items():
        text = text.replace("{" + k + "}", str(v))
    con.execute(text)


def build(con: duckdb.DuckDBPyConnection, raw_dir: Path | None = None) -> list[dict]:
    """raw_dir given: load the BDG2 files first. Otherwise src_* tables must already exist (tests)."""
    if raw_dir is not None:
        run_sql(con, "01_load.sql", RAW=raw_dir.as_posix())
    for step in ("02_quality.sql", "03_dimensions.sql", "04_facts.sql", "05_checks.sql"):
        run_sql(con, step)
    return checks(con)


def checks(con: duckdb.DuckDBPyConnection) -> list[dict]:
    rows = con.execute("select check_name, expected, actual from model_checks").fetchall()
    total_kwh = con.execute("select coalesce(sum(kwh), 0) from fact_electricity_daily").fetchone()[0]
    out = []
    for name, expected, actual in rows:
        tol = 1e-9 * max(total_kwh, 1.0) if name.startswith("valid kWh") else 0.0
        out.append({"check": name, "expected": expected, "actual": actual, "pass": abs(actual - expected) <= tol})
    return out


def export(con: duckdb.DuckDBPyConnection, out_dir: Path) -> dict:
    """Parquet files to load into a Fabric lakehouse (one file per model table)."""
    out_dir.mkdir(parents=True, exist_ok=True)
    sizes = {}
    for t in MODEL_TABLES:
        path = out_dir / f"{t}.parquet"
        con.execute(f"copy {t} to '{path.as_posix()}' (format parquet, compression zstd)")
        sizes[t] = con.execute(f"select count(*) from {t}").fetchone()[0]
    return sizes
