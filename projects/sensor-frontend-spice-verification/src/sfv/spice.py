"""ngspice netlists for each functional stage and a small batch runner."""
from __future__ import annotations

import re
import subprocess
import tempfile
from pathlib import Path

import numpy as np

from . import design as d

OPAMP_SUBCKT = f"""
* Single-pole op-amp macro model (MCP6001 class): A0, GBW, input offset, rail-to-rail output
.subckt OPA inp inn out vdd vss params: vos=0
Vos inp inpi DC {{vos}}
Eg n1 0 inpi inn {d.OPAMP_A0:g}
Rp n1 n2 1k
Cp n2 0 {d.OPAMP_A0 / (2 * np.pi * d.OPAMP_GBW * 1e3):.6g}
Bo n3 0 V = max(min(V(n2), V(vdd)-0.025), V(vss)+0.025)
Ro n3 out 50
.ends
"""


def frontend_netlist(r_ntc: float, *, vref=d.LDO_VOUT, r_fix=d.R_FIX, r1=d.SK_R1, r2=d.SK_R2,
                     c1=d.SK_C1, c2=d.SK_C2, vos=0.0, r_iso=d.R_ISO, c_adc=d.C_ADC,
                     source="DC", analysis="") -> str:
    """Divider -> unity-gain Sallen-Key -> isolation R + ADC pin capacitor.

    source: SPICE source spec for the stimulus added in series with the divider mid-point
    (used for AC and step analyses); the divider itself is driven from AVCC = vref.
    """
    return f"""* SIB-1 analog front end
{OPAMP_SUBCKT}
Vavcc avcc 0 DC {vref}
Rfix avcc mid {r_fix}
Rntc mid 0 {r_ntc}
Vsig sk_in mid {source}
R1 sk_in a {r1}
R2 a b {r2}
C1 a vout {c1}
C2 b 0 {c2}
Xop b vout vout avcc 0 OPA vos={vos}
Riso vout adc {r_iso}
Cadc adc 0 {c_adc}
{analysis}
.end
"""


def run(netlist: str) -> str:
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp) / "c.cir"
        p.write_text(netlist)
        out = subprocess.run(["ngspice", "-b", str(p)], capture_output=True, text=True, timeout=300,
                             cwd=tmp)
        if out.returncode != 0:
            raise RuntimeError(out.stdout[-2000:] + out.stderr[-2000:])
        return out.stdout


def _table(stdout: str, name: str) -> np.ndarray:
    """Parse wrdata-style text written by a control block between BEGIN/END markers."""
    m = re.search(rf"BEGIN {name}\n(.*?)END {name}", stdout, re.S)
    if not m:
        raise RuntimeError(f"no table {name} in ngspice output:\n{stdout[-1500:]}")
    rows = [list(map(float, ln.split())) for ln in m.group(1).strip().splitlines() if ln.strip()]
    return np.array(rows)


def run_table(netlist_body: str, control: str, name: str) -> np.ndarray:
    with tempfile.TemporaryDirectory() as tmp:
        data = Path(tmp) / f"{name}.txt"
        ctl = control.replace("@OUT@", str(data))
        net = netlist_body.replace(".end\n", f".control\n{ctl}\n.endc\n.end\n")
        p = Path(tmp) / "c.cir"
        p.write_text(net)
        out = subprocess.run(["ngspice", "-b", str(p)], capture_output=True, text=True, timeout=600,
                             cwd=tmp)
        if not data.exists():
            raise RuntimeError(out.stdout[-2500:] + out.stderr[-1500:])
        rows = [list(map(float, ln.split())) for ln in data.read_text().strip().splitlines()
                if ln.strip() and not ln.lstrip().startswith(("I", "*"))]
        return np.array(rows)


def op_adc_voltage(r_ntc: float, **kw) -> float:
    t = run_table(frontend_netlist(r_ntc, **kw), "op\nwrdata @OUT@ v(adc)", "op")
    return float(t[-1, -1])


def supply_netlist(vin: float, i_load: float) -> str:
    """Reverse-polarity Schottky -> LDO (behavioural: regulation + dropout resistance) -> load."""
    return f"""* SIB-1 supply stage
{d.SCHOTTKY_MODEL}
Vin vin 0 DC {vin}
D1 vin vd DSCH
Cin vd 0 1u
Bldo vreg 0 V = min({d.LDO_VOUT}, V(vd) - {d.LDO_RDO}*I(Vsense))
Vsense vreg v3 DC 0
Bq vd 0 I = I(Vsense) + 50u
Cout v3 0 1u
Iload v3 0 DC {i_load}
.end
"""
