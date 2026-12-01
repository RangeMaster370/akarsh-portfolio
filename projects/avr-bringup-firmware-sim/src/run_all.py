"""Build the firmware and simulator, run the scenario matrix and regenerate results/."""
import hashlib
import json
import platform
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
OUT = ROOT / "results"

import bringup as bu  # noqa: E402
import plots  # noqa: E402

FAULTS = [  # name, simulator arguments, tests expected to fail
    ("nominal 25 °C", [], []),
    ("TMP102 missing (no ACK)", ["--no-tmp102"], ["tmp102", "xcheck"]),
    ("EEPROM missing (no ACK)", ["--no-eeprom"], ["eeprom"]),
    ("EEPROM bit 4 stuck at 0", ["--eeprom-stuck-bit"], ["eeprom"]),
    ("NTC open circuit", ["--ntc-mv", "3300"], ["ntc", "xcheck"]),
    ("NTC short circuit", ["--ntc-mv", "0"], ["ntc", "xcheck"]),
    ("Input low (4.2 V)", ["--vin-mv", "4200"], ["supply"]),
    ("Sensors disagree by 5 °C", ["--tmp102-cdeg", "3000"], ["xcheck"]),
    ("Calibration CRC corrupted", ["--cal-corrupt", "--cal-offset-cdeg", "50"], []),
]


def main():
    OUT.mkdir(exist_ok=True)
    bu.build()

    sweep = []
    for t in range(-20, 101, 5):
        r = bu.simulate("--ntc-mv", bu.ntc_mv(t), "--tmp102-cdeg", t * 100)
        code = int(r.values["NTC.code"])
        t_fw = float(r.values["NTC.T"])
        sweep.append({"temp_c": t, "ntc_mv": bu.ntc_mv(t), "adc_code": code, "fw_ntc_c": t_fw,
                      "fw_tmp102_c": float(r.values["TMP102.T"]), "ntc_error_c": round(t_fw - t, 3),
                      "ref_from_code_c": round(bu.ref_code_to_temp(code), 3) if 0 < code < 1024 else None,
                      "all_pass": all(r.results.values()), "time_ms": r.time_ms})
    with open(OUT / "temperature_sweep.csv", "w") as f:
        f.write(",".join(sweep[0]) + "\n")
        f.writelines(",".join(str(v) for v in row.values()) + "\n" for row in sweep)

    matrix = []
    for name, args, expect in FAULTS:
        r = bu.simulate(*args)
        failed = sorted(k for k, ok in r.results.items() if not ok)
        matrix.append({"scenario": name, "args": " ".join(args), "results": r.results, "failed": failed,
                       "expected_failed": sorted(expect), "detected_as_expected": failed == sorted(expect),
                       "status_led": r.led, "time_ms": r.time_ms, "log": r.lines})
    (OUT / "fault_matrix.json").write_text(json.dumps(matrix, indent=2, ensure_ascii=False))
    cal = bu.simulate("--cal-offset-cdeg", "50")

    lib = bu.host_library()
    host_err = max(abs(lib.ntc_code_to_centideg(c) / 100 - bu.ref_code_to_temp(c)) for c in range(8, 1017))
    size = bu.firmware_size()
    modules = bu.size_by_module()

    in_range = [s for s in sweep if 0 <= s["temp_c"] <= 85]
    summary = {
        "provenance": "simavr (built from source) running the avr-gcc firmware with C models of the SIB-1 "
                      "sensors and EEPROM; inputs are nominal-part voltages, not measurements.",
        "toolchain": {"avr_gcc": subprocess.run(["avr-gcc", "-dumpversion"], capture_output=True, text=True).stdout.strip(),
                      "simavr_commit": _simavr_commit()},
        "firmware": {**size, "modules_flash_bytes": modules},
        "self_test": {"tests": bu.TESTS, "nominal_time_ms": matrix[0]["time_ms"],
                      "nominal_result": "PASS" if not matrix[0]["failed"] else "FAIL"},
        "temperature_sweep": {
            "points": len(sweep), "range_c": [sweep[0]["temp_c"], sweep[-1]["temp_c"]],
            "max_abs_ntc_error_0_85_c": max(abs(s["ntc_error_c"]) for s in in_range),
            "max_abs_ntc_error_full_c": max(abs(s["ntc_error_c"]) for s in sweep),
            "all_pass_0_85": all(s["all_pass"] for s in in_range),
            "max_abs_tmp102_error_c": max(abs(s["fw_tmp102_c"] - s["temp_c"]) for s in sweep)},
        "faults": {"scenarios": len(matrix) - 1,
                   "detected_as_expected": sum(m["detected_as_expected"] for m in matrix[1:]),
                   "nominal_led_on": matrix[0]["status_led"] == 1,
                   "fault_led_off": all(m["status_led"] == 0 for m in matrix[1:] if m["failed"])},
        "calibration": {"offset_applied_c": float(cal.values["NTC.T"]) - float(matrix[0]["log"][3].split("T=")[1].split()[0]),
                        "corrupted_record_ignored": "invalid" in " ".join(matrix[-1]["log"])},
        "host_unit": {"max_c_vs_python_conversion_error_c": round(host_err, 4),
                      "crc8_check_value_123456789": hex(lib.crc8(b"123456789", 9))},
    }
    (OUT / "summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False))
    (OUT / "nominal_uart_log.txt").write_text("\n".join(matrix[0]["log"]) + "\n")

    plots.sweep(sweep, OUT / "temperature_sweep.svg")
    plots.fault_matrix(matrix, bu.TESTS, OUT / "fault_matrix.svg")
    plots.flash(modules, size, OUT / "flash_usage.svg")
    (OUT / "REPORT.md").write_text(report(summary, matrix))
    manifest = {"generated_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "python": platform.python_version(),
                "results": {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                            for p in sorted(OUT.iterdir()) if p.name != "manifest.json"}}
    (OUT / "manifest.json").write_text(json.dumps(manifest, indent=2))
    print(json.dumps(summary, indent=1, ensure_ascii=False))


def _simavr_commit():
    import os
    src = Path(os.environ.get("SIMAVR", Path.home() / "tools/simavr-src/simavr"))
    r = subprocess.run(["git", "-C", str(src), "rev-parse", "--short", "HEAD"], capture_output=True, text=True)
    return r.stdout.strip() or "unknown"


def report(s, matrix):
    lines = ["# Results report", "", s["provenance"], "",
             f"Firmware: {s['firmware']['flash_bytes']} B flash ({s['firmware']['flash_pct']} %), "
             f"{s['firmware']['ram_bytes']} B RAM ({s['firmware']['ram_pct']} %); self-test {s['self_test']['nominal_time_ms']:.1f} ms simulated.", "",
             f"Temperature sweep {s['temperature_sweep']['range_c'][0]} to {s['temperature_sweep']['range_c'][1]} °C: "
             f"max NTC error {s['temperature_sweep']['max_abs_ntc_error_0_85_c']:.2f} °C over 0-85 °C.", "",
             "## Fault matrix", "", "| Scenario | Failed tests | Expected | Status LED |", "|---|---|---|---|"]
    lines += [f"| {m['scenario']} | {', '.join(m['failed']) or 'none'} | {', '.join(m['expected_failed']) or 'none'} | "
              f"{'on' if m['status_led'] else 'off'} |" for m in matrix]
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    main()
