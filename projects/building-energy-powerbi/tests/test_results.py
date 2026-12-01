import csv
import json
from pathlib import Path

import pytest

RES = Path(__file__).resolve().parents[1] / "results"


@pytest.mark.skipif(not (RES / "summary.json").exists(), reason="run src/run_all.py first")
def test_full_run_passed_every_model_check():
    s = json.loads((RES / "summary.json").read_text())
    assert s["checks"]["passed"] == s["checks"]["total"] == 9
    q = s["quality"]
    assert q["valid_hours"] + q["rejected_hours"] == q["hourly_readings"] == 1578 * 17544


@pytest.mark.skipif(not (RES / "dax_reference.csv").exists(), reason="run src/run_all.py first")
def test_reference_table_covers_every_measure_in_measures_dax():
    dax = (Path(__file__).resolve().parents[1] / "powerbi" / "measures.dax").read_text()
    names = {line.split(" =")[0] for line in dax.splitlines() if line.endswith(" =") and not line.startswith("//")}
    with (RES / "dax_reference.csv").open() as f:
        ref = {r["measure"] for r in csv.DictReader(f)}
    assert names == ref
