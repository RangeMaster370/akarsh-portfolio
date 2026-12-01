"""Run every study and regenerate results/. Keep all reported numbers in summary.json."""
import hashlib
import json
import platform
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
OUT = ROOT / "results"

from sfv import design as d, plots, studies  # noqa: E402

MC_RUNS = 400
MC_TEMPS = (0.0, 25.0, 60.0, 85.0)


def main():
    OUT.mkdir(exist_ok=True)
    dc = studies.dc_transfer()
    dc.to_csv(OUT / "dc_transfer.csv", index=False)
    ac, ac_m = studies.ac_response()
    ac.to_csv(OUT / "ac_response.csv", index=False)
    st, st_m = studies.step_response()
    st.iloc[::20].to_csv(OUT / "step_response.csv", index=False)
    sp, sp_m = studies.supply_sweep()
    sp.to_csv(OUT / "supply_sweep.csv", index=False)
    mc, mc_m = studies.monte_carlo(n=MC_RUNS, temps=MC_TEMPS)
    mc.to_csv(OUT / "monte_carlo.csv", index=False)

    plots.transfer(dc, OUT / "transfer.svg")
    plots.bode(ac, ac_m, OUT / "ac_response.svg")
    plots.monte_carlo(mc_m, MC_TEMPS, OUT / "monte_carlo.svg")
    plots.supply(sp, OUT / "supply.svg")
    plots.step(st, st_m, OUT / "step_response.svg")

    in_range = dc[(dc.temp_c >= 0) & (dc.temp_c <= 85)]
    ngspice = subprocess.run(["ngspice", "--version"], capture_output=True, text=True).stdout
    summary = {
        "provenance": "ngspice simulations of the SIB-1 design values in src/sfv/design.py; component "
                      "parameters are datasheet-class assumptions (docs/METHOD.md), not bench measurements.",
        "ngspice": next((ln.strip("* ").strip() for ln in ngspice.splitlines() if "ngspice-" in ln), "ngspice"),
        "dc_transfer": {
            "max_spice_vs_hand_calc_mv": float((dc.v_adc_spice - dc.v_adc_hand).abs().max() * 1e3),
            "max_code_conversion_error_c": float((dc.temp_from_code_c - dc.temp_c).abs().max()),
            "resolution_0_85c_worst_c_per_count": float(in_range.quantisation_c.max()),
            "resolution_25c_c_per_count": float(dc.loc[dc.temp_c == 25, "quantisation_c"].iloc[0]),
        },
        "ac": ac_m,
        "step": st_m,
        "supply": sp_m,
        "monte_carlo": {"runs_per_config": MC_RUNS, "temps_c": list(MC_TEMPS), "configs": mc_m},
        "design": {"fc_hand_hz": d.sk_fc_q()[0], "q_hand": d.sk_fc_q()[1], "lsb_mv": studies.LSB * 1e3},
    }
    (OUT / "summary.json").write_text(json.dumps(summary, indent=2))
    (OUT / "REPORT.md").write_text(report(summary))
    manifest = {"generated_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "python": platform.python_version(), "ngspice": summary["ngspice"],
                "results": {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                            for p in sorted(OUT.iterdir()) if p.name != "manifest.json"}}
    (OUT / "manifest.json").write_text(json.dumps(manifest, indent=2))
    print(json.dumps({k: summary[k] for k in ("dc_transfer", "step", "supply")}, indent=1))


def report(s):
    mc = s["monte_carlo"]["configs"]
    lines = ["# Results report", "", s["provenance"], "", "## Stage results", "",
             "| Stage | Check | Result |", "|---|---|---|",
             f"| 1 Supply | Lowest input still regulating at 15 mA | {s['supply']['15mA']['min_vin_in_regulation']:.2f} V |",
             f"| 1 Supply | LDO headroom above dropout at 4.75 V, 250 mA | {s['supply']['250mA']['headroom_at_vin_min_v']:.2f} V |",
             f"| 2 Divider | SPICE vs hand calculation | max {s['dc_transfer']['max_spice_vs_hand_calc_mv']:.3f} mV |",
             f"| 2-4 Chain | Resolution 0-85 °C (worst) | {s['dc_transfer']['resolution_0_85c_worst_c_per_count']:.3f} °C/count |",
             f"| 3 Filter | f-3dB at 25 °C (hand calc ideal source {s['design']['fc_hand_hz']:.1f} Hz) | {s['ac']['25']['f3db_hz']:.2f} Hz |",
             f"| 3 Filter | Gain at 50 Hz, 25 °C | {s['ac']['25']['gain_50hz_db']:.1f} dB |",
             f"| 3-4 Step | Settling to 0.5 LSB | {s['step']['settle_half_lsb_ms']:.0f} ms |",
             "", "## Monte Carlo (95th percentile |error|, worst temperature)", "",
             "| Configuration | Worst p95 |", "|---|---|"]
    lines += [f"| {k} | {v['worst_p95_c']:.2f} °C |" for k, v in mc.items()]
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    main()
