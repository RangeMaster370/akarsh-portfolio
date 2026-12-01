"""Rebuild everything: raw BDG2 files -> quality rules -> star schema -> checks -> reference values -> findings.

Usage: python src/run_all.py  (expects data/raw/{electricity,metadata,weather}.csv, see data/fetch_bdg2.py)
"""
from __future__ import annotations

import csv
import hashlib
import json
import sys
import time
from pathlib import Path

import duckdb
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from bem import analysis, pipeline, reference  # noqa: E402

RAW, RES, MODEL = ROOT / "data" / "raw", ROOT / "results", ROOT / "model"
plt.rcParams.update({"figure.figsize": (9, 4.6), "figure.dpi": 100, "font.size": 10, "axes.spines.top": False,
                     "axes.spines.right": False, "svg.hashsalt": "bem"})
TEAL, GREY = "#0E6E78", "#9CA3AF"


def sha(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> int:
    t0 = time.time()
    RES.mkdir(exist_ok=True)
    con = duckdb.connect()
    checks = pipeline.build(con, RAW)
    sizes = pipeline.export(con, MODEL)
    analysis.building_years(con)
    q, yoy, eui, ao = analysis.quality(con), analysis.like_for_like_yoy(con), analysis.eui_by_use(con), analysis.always_on(con)
    ref = reference.table(con)
    with (RES / "dax_reference.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["context", "measure", "expected"])
        w.writeheader()
        for r in ref:
            v = r["expected"]
            w.writerow({**r, "expected": "" if v is None else (f"{v:.6f}" if isinstance(v, float) else v)})
    with (RES / "model_checks.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["check", "expected", "actual", "pass"])
        w.writeheader()
        w.writerows(checks)

    # plots
    fig, ax = plt.subplots()
    names = list(q["rejected_by_rule"].keys())
    ax.barh(names[::-1], [q["rejected_by_rule"][n] / 1e6 for n in names][::-1], color=TEAL)
    ax.set_xlabel("rejected hourly readings (millions)")
    ax.set_title(f"Data-quality rules: {q['rejected_hours']:,} of {q['hourly_readings']:,} readings rejected")
    fig.tight_layout(); fig.savefig(RES / "rejects_by_rule.svg"); plt.close(fig)

    fig, ax = plt.subplots()
    ax.barh([e["primary_use"] for e in eui][::-1], [e["median_kwh_m2"] for e in eui][::-1], color=TEAL)
    ax.set_xlabel("median electricity use 2017 (kWh per m²), buildings with ≥90 % valid hours")
    ax.set_title("Electricity use intensity by building type")
    fig.tight_layout(); fig.savefig(RES / "eui_by_use.svg"); plt.close(fig)

    fig, ax = plt.subplots()
    ax.hist(ao["ratios"], bins=30, color=TEAL)
    ax.axvline(analysis.ALWAYS_ON_RATIO, color=GREY, ls="--")
    ax.set_xlabel("weekend ÷ weekday average daily kWh (complete days), offices 2017")
    ax.set_ylabel("buildings")
    ax.set_title(f"{ao['flagged']} of {ao['buildings']} offices use ≥90 % of weekday power at weekends")
    fig.tight_layout(); fig.savefig(RES / "office_weekend_ratio.svg"); plt.close(fig)

    summary = {
        "data": {"source": "Building Data Genome Project 2 (Miller et al. 2020), github.com/buds-lab/building-data-genome-project-2, licence CC BY-SA 4.0",
                 "files": {p.name: sha(p) for p in sorted(RAW.glob('*.csv'))}},
        "parameters": pipeline.PARAMS | {"MIN_COVERAGE": analysis.MIN_COVERAGE, "ALWAYS_ON_RATIO": analysis.ALWAYS_ON_RATIO},
        "quality": q, "model_tables": sizes,
        "checks": {"passed": sum(c["pass"] for c in checks), "total": len(checks)},
        "dax_reference_values": len(ref),
        "like_for_like_yoy_2017_vs_2016": yoy,
        "eui_2017_by_use": eui,
        "always_on_offices_2017": {k: v for k, v in ao.items() if k != "ratios"},
        "runtime_s": round(time.time() - t0, 1),
    }
    (RES / "summary.json").write_text(json.dumps(summary, indent=2))
    (RES / "manifest.json").write_text(json.dumps({p.name: sha(p) for p in sorted(RES.iterdir()) if p.name != "manifest.json"}, indent=2))
    print(json.dumps({k: summary[k] for k in ("quality", "checks", "like_for_like_yoy_2017_vs_2016", "always_on_offices_2017")}, indent=1))
    return 0 if all(c["pass"] for c in checks) else 1


if __name__ == "__main__":
    raise SystemExit(main())
