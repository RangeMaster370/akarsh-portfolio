"""Build helpers, scenario runner and parsers for the SIB-1 bring-up firmware simulation."""
from __future__ import annotations

import ctypes
import math
import os
import re
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / "build"
ELF = BUILD / "sib_bringup.elf"
SIM = BUILD / "sibsim"

# board values (same as the KiCad and SPICE projects)
AVCC_MV = 3300.0
R25, B, R_FIX, T0 = 10e3, 3380.0, 10e3, 298.15
TESTS = ["supply", "ntc", "tmp102", "xcheck", "eeprom"]


def build():
    subprocess.run(["make", "-C", str(ROOT / "firmware"), f"BUILD={BUILD}"], check=True, capture_output=True)
    subprocess.run(["make", "-C", str(ROOT / "sim"), f"BUILD={BUILD}"], check=True, capture_output=True)


def ntc_mv(t_c: float) -> int:
    """Voltage at ADC0 for an NTC temperature (unity-gain buffer, nominal parts)."""
    r = R25 * math.exp(B * (1 / (t_c + 273.15) - 1 / T0))
    return round(AVCC_MV * r / (r + R_FIX))


def ref_code_to_temp(code: int) -> float:
    ratio = code / 1024
    r = R_FIX * ratio / (1 - ratio)
    return 1 / (1 / T0 + math.log(r / R25) / B) - 273.15


@dataclass
class Run:
    lines: list
    results: dict      # test -> True/False
    values: dict
    state: str
    time_ms: float
    cycles: int
    led: int
    ee_page: str


def simulate(*args: str) -> Run:
    out = subprocess.run([str(SIM), str(ELF), *map(str, args)], capture_output=True, text=True, timeout=120)
    lines = [ln for ln in out.stdout.splitlines() if ln and not ln.startswith("Loaded")]
    names = {"SUPPLY": "supply", "NTC": "ntc", "TMP102": "tmp102", "XCHECK": "xcheck", "EEPROM": "eeprom"}
    results, values = {}, {}
    for ln in lines:
        key = ln.split(" ", 1)[0]
        if key in names and ln.endswith(("PASS", "FAIL")):
            results[names[key]] = ln.endswith("PASS")
        for k, v in re.findall(r"(\w+)=(-?[\w.]+)", ln):
            values[f"{key}.{k}"] = v
    sim = re.search(r"SIM state=(\w+) cycles=(\d+) time_ms=([\d.]+) led=(\d) ee_test_page=(\w+)", out.stdout)
    if not sim:
        raise RuntimeError(out.stdout + out.stderr)
    return Run(lines, results, values, sim[1], float(sim[3]), int(sim[2]), int(sim[4]), sim[5])


def host_library() -> ctypes.CDLL:
    """Compile firmware/convert.c for the host and load it, so the same C code can be unit-tested."""
    tmp = Path(tempfile.mkdtemp())
    so = tmp / "libconvert.so"
    subprocess.run(["gcc", "-O2", "-std=c11", "-Wall", "-Wextra", "-Werror", "-fPIC", "-shared",
                    str(ROOT / "firmware/convert.c"), "-o", str(so), "-lm"], check=True, capture_output=True)
    lib = ctypes.CDLL(str(so))
    lib.ntc_code_to_centideg.restype = ctypes.c_int16
    lib.ntc_code_to_centideg.argtypes = [ctypes.c_uint16]
    lib.vmon_code_to_mv.restype = ctypes.c_uint16
    lib.vmon_code_to_mv.argtypes = [ctypes.c_uint16, ctypes.c_uint32, ctypes.c_uint32]
    lib.tmp102_raw_to_centideg.restype = ctypes.c_int16
    lib.tmp102_raw_to_centideg.argtypes = [ctypes.c_uint8, ctypes.c_uint8]
    lib.crc8.restype = ctypes.c_uint8
    lib.crc8.argtypes = [ctypes.c_char_p, ctypes.c_uint8]
    lib.cal_decode.restype = ctypes.c_uint8
    lib.cal_decode.argtypes = [ctypes.c_char_p, ctypes.c_void_p]
    return lib


def firmware_size() -> dict:
    out = subprocess.run(["avr-size", "-A", str(ELF)], capture_output=True, text=True, check=True).stdout
    sec = {m[1]: int(m[2]) for m in re.finditer(r"^\.(\w+)\s+(\d+)", out, re.M)}
    return {"flash_bytes": sec.get("text", 0) + sec.get("data", 0), "ram_bytes": sec.get("data", 0) + sec.get("bss", 0),
            "flash_pct": round(100 * (sec.get("text", 0) + sec.get("data", 0)) / 32768, 1),
            "ram_pct": round(100 * (sec.get("data", 0) + sec.get("bss", 0)) / 2048, 1)}


def size_by_module() -> dict:
    """Flash bytes per source module (compiled separately with the firmware flags)."""
    sizes = {}
    with tempfile.TemporaryDirectory() as tmp:
        for src in ("main.c", "hal.c", "convert.c"):
            obj = Path(tmp) / (src + ".o")
            subprocess.run(["avr-gcc", "-mmcu=atmega328p", "-DF_CPU=8000000UL", "-Os", "-std=c11", "-c",
                            str(ROOT / "firmware" / src), "-o", str(obj)], check=True, capture_output=True)
            out = subprocess.run(["avr-size", str(obj)], capture_output=True, text=True, check=True).stdout
            text, data = map(int, out.splitlines()[1].split()[:2])
            sizes[src] = text + data
    return sizes
