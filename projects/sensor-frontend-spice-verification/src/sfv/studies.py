"""Stage-by-stage studies of the SIB-1 front end and supply, all simulated in ngspice."""
from __future__ import annotations

import math
import re
import subprocess
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd

from . import design as d
from . import spice

LSB = d.LDO_VOUT / 2 ** d.ADC_BITS


# ---- stage 2+3: DC transfer over temperature -----------------------------------------------
def dc_transfer(temps=np.arange(-20, 101, 5)) -> pd.DataFrame:
    rows = []
    for t in temps:
        v = spice.op_adc_voltage(d.ntc_r(float(t)))
        code = round(v / d.LDO_VOUT * 2 ** d.ADC_BITS)
        rows.append({"temp_c": float(t), "r_ntc_ohm": d.ntc_r(float(t)), "v_adc_spice": v,
                     "v_adc_hand": d.divider_v(float(t)), "adc_code": code,
                     "temp_from_code_c": d.code_to_temp(code)})
    df = pd.DataFrame(rows)
    df["counts_per_c"] = -np.gradient(df.adc_code.astype(float), df.temp_c)
    df["quantisation_c"] = 1.0 / df.counts_per_c
    return df


# ---- stage 3: Sallen-Key AC response at three temperatures ---------------------------------
def ac_response(temps=(-20.0, 25.0, 100.0)) -> tuple[pd.DataFrame, dict]:
    frames, metrics = [], {}
    for t in temps:
        net = spice.frontend_netlist(d.ntc_r(t), source="DC 0 AC 1")
        tab = spice.run_table(net, "ac dec 60 0.1 10k\nwrdata @OUT@ vdb(adc)", "ac")
        f, db = tab[:, 0], tab[:, 1]
        f3 = float(np.interp(-3.0, db[::-1], f[::-1]))
        a50 = float(np.interp(50.0, f, db))
        peak = float(db.max())
        frames.append(pd.DataFrame({"temp_c": t, "freq_hz": f, "gain_db": db}))
        metrics[f"{t:g}"] = {"f3db_hz": f3, "gain_50hz_db": a50, "peak_db": peak,
                             "source_impedance_ohm": d.ntc_r(t) * d.R_FIX / (d.ntc_r(t) + d.R_FIX)}
    fc, q = d.sk_fc_q()
    metrics["hand_calc_ideal_source"] = {"fc_hz": fc, "q": q}
    return pd.concat(frames, ignore_index=True), metrics


# ---- stage 3+4: step response and settling to 0.5 LSB --------------------------------------
def step_response(step_v=0.1) -> tuple[pd.DataFrame, dict]:
    net = spice.frontend_netlist(d.ntc_r(25.0), source=f"PULSE(0 {step_v} 10m 1u 1u 1 2)")
    tab = spice.run_table(net, "tran 50u 400m 0 50u\nwrdata @OUT@ v(adc)", "tran")
    t, v = tab[:, 0], tab[:, 1]
    v0 = float(np.interp(9e-3, t, v))
    final = v0 + step_v
    err = np.abs(v - final)
    after = t >= 10e-3
    outside = np.where(after & (err > LSB / 2))[0]
    settle = float(t[outside[-1]] - 10e-3) if len(outside) else 0.0
    overshoot = float((v[after].max() - final) / step_v * 100)
    df = pd.DataFrame({"time_s": t, "v_adc": v})
    return df, {"step_v": step_v, "settle_half_lsb_ms": settle * 1e3, "overshoot_pct": overshoot,
                "half_lsb_mv": LSB / 2 * 1e3}


# ---- stage 1: supply headroom ----------------------------------------------------------------
def supply_sweep(vins=np.round(np.arange(3.5, 5.51, 0.05), 3), loads=(d.LOAD_BUDGET_A, 0.25)):
    rows = []
    for il in loads:
        for vin in vins:
            tab = spice.run_table(spice.supply_netlist(float(vin), il), "op\nwrdata @OUT@ v(vd) v(v3)", "s")
            rows.append({"load_a": il, "vin": float(vin), "v_ldo_in": float(tab[0, 1]), "v_out": float(tab[0, 3])})
    df = pd.DataFrame(rows)
    res = {}
    for il, g in df.groupby("load_a"):
        reg = g[g.v_out >= d.LDO_VOUT * 0.999]
        at_min = g.iloc[(g.vin - d.VIN_MIN).abs().argmin()]
        res[f"{il * 1e3:g}mA"] = {"min_vin_in_regulation": float(reg.vin.min()),
                                   "schottky_drop_at_vin_min_v": float(at_min.vin - at_min.v_ldo_in),
                                   "headroom_at_vin_min_v": float(at_min.v_ldo_in - d.LDO_VOUT - d.LDO_RDO * il)}
    return df, res


# ---- Monte Carlo: tolerance stack-up of the temperature reading ----------------------------
CONFIGS = {
    "1 % R_fix, ratiometric": {"rfix_tol": 0.01, "ratiometric": True, "vos": True},
    "0.1 % R_fix, ratiometric": {"rfix_tol": 0.001, "ratiometric": True, "vos": True},
    "0.1 % R_fix, fixed 3.3 V reference": {"rfix_tol": 0.001, "ratiometric": False, "vos": True},
    "0.1 % R_fix, ratiometric, zero offset": {"rfix_tol": 0.001, "ratiometric": True, "vos": False},
}


def _mc_netlist():
    net = spice.frontend_netlist("{rntc}", vref="{vref}", r_fix="{rfix}", vos="{vos}")
    return net.replace("* SIB-1 analog front end", "* SIB-1 MC\n.param rntc=10k vref=3.3 rfix=10k vos=0")


def monte_carlo(n=250, temps=(0.0, 25.0, 60.0, 85.0), seed=7) -> tuple[pd.DataFrame, dict]:
    rng = np.random.default_rng(seed)
    samples = []
    for cfg, c in CONFIGS.items():
        for k in range(n):
            r25 = d.R25 * (1 + rng.uniform(-0.01, 0.01))
            b = d.B * (1 + rng.uniform(-0.01, 0.01))
            rfix = d.R_FIX * (1 + rng.uniform(-c["rfix_tol"], c["rfix_tol"]))
            vldo = d.LDO_VOUT * (1 + rng.uniform(-d.LDO_TOL, d.LDO_TOL))
            vos = rng.uniform(-d.OPAMP_VOS_MAX, d.OPAMP_VOS_MAX) if c["vos"] else 0.0
            for t in temps:
                samples.append({"config": cfg, "run": k, "temp_c": t,
                                "rntc": r25 * math.exp(b * (1 / (t + 273.15) - 1 / d.T0)),
                                "rfix": rfix, "vref": vldo, "vos": vos,
                                "adc_ref": vldo if c["ratiometric"] else d.LDO_VOUT})
    df = pd.DataFrame(samples)
    lines = []
    for i, s in df.iterrows():
        lines.append(f"alterparam rntc={s.rntc:.6g}\nalterparam rfix={s.rfix:.6g}\n"
                     f"alterparam vref={s.vref:.6g}\nalterparam vos={s.vos:.6g}\nreset\nop\n"
                     f"echo MC {i} $&v(adc)")
    with tempfile.TemporaryDirectory() as tmp:
        net = _mc_netlist().replace(".end\n", ".control\n" + "\n".join(lines) + "\n.endc\n.end\n")
        p = Path(tmp) / "mc.cir"
        p.write_text(net)
        out = subprocess.run(["ngspice", "-b", str(p)], capture_output=True, text=True, timeout=1800, cwd=tmp)
    vals = {int(m[1]): float(m[2]) for m in re.finditer(r"^MC (\d+) (\S+)", out.stdout, re.M)}
    if len(vals) != len(df):
        raise RuntimeError(f"Monte Carlo returned {len(vals)} of {len(df)} points\n{out.stdout[-1500:]}")
    df["v_adc"] = [vals[i] for i in range(len(df))]
    full = 2 ** d.ADC_BITS
    df["code"] = np.clip(np.round(df.v_adc / df.adc_ref * full), 1, full - 1)
    df["temp_read_c"] = [d.code_to_temp(c) for c in df.code]
    df["error_c"] = df.temp_read_c - df.temp_c
    stats = {}
    for cfg, g in df.groupby("config", sort=False):
        stats[cfg] = {f"{t:g}C": {"p95_abs_error_c": float(np.percentile(gg.error_c.abs(), 95)),
                                   "max_abs_error_c": float(gg.error_c.abs().max()),
                                   "mean_error_c": float(gg.error_c.mean())}
                      for t, gg in g.groupby("temp_c")}
        stats[cfg]["worst_p95_c"] = max(v["p95_abs_error_c"] for v in stats[cfg].values())
    return df, stats
