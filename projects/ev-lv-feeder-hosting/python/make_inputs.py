"""Generate the fixed, seeded input data for the MATLAB study (so MATLAB and Octave read identical inputs).

All profiles are synthetic. Household demand follows a hand-built shape that resembles the German H0
standard load profile (winter workday / summer weekend); it is NOT the official BDEW table.
"""
import numpy as np, pandas as pd, pathlib
rng = np.random.default_rng(2026)
OUT = pathlib.Path(__file__).resolve().parents[1] / "data"
OUT.mkdir(exist_ok=True)
DT = 0.25                      # h, 15-minute steps
T = 96
FEEDER_LEN_M = [300, 450, 600, 750]    # four radial feeders behind one 400 kVA transformer
HOUSES_PER_FEEDER = 32
N = len(FEEDER_LEN_M) * HOUSES_PER_FEEDER

# ---------- network: nodes and branches (node 0 = MV slack, node 1 = LV busbar)
rows, nodes = [], [{"node": 0, "feeder": 0, "pos": 0}, {"node": 1, "feeder": 0, "pos": 0}]
rows.append({"from": 0, "to": 1, "type": "trafo", "length_km": 0})
nid = 2
for f, L in enumerate(FEEDER_LEN_M, start=1):
    prev = 1
    seg = L / HOUSES_PER_FEEDER / 1000
    for k in range(HOUSES_PER_FEEDER):
        nodes.append({"node": nid, "feeder": f, "pos": k + 1})
        rows.append({"from": prev, "to": nid, "type": "NAYY4x150", "length_km": round(seg, 6)})
        prev = nid; nid += 1
pd.DataFrame(nodes).to_csv(OUT / "nodes.csv", index=False)
pd.DataFrame(rows).to_csv(OUT / "branches.csv", index=False)

# ---------- household demand (kW), two days
def shape(hours, kind):
    h = hours % 24
    if kind == "winter_workday_from_noon":
        base = 0.30 + 0.25*np.exp(-((h-7.0)/1.2)**2) + 0.35*np.exp(-((h-12.5)/1.5)**2) + 1.00*np.exp(-((h-19.0)/2.0)**2)
        base += 0.05*np.exp(-((h-22.5)/1.0)**2)
    else:  # summer weekend
        base = 0.25 + 0.30*np.exp(-((h-9.5)/1.8)**2) + 0.45*np.exp(-((h-13.0)/1.8)**2) + 0.55*np.exp(-((h-19.5)/2.0)**2)
    return base
def households(kind, start_hour, annual_kwh):
    hours = start_hour + np.arange(T) * DT
    s = shape(hours, kind)
    s = s / s.mean()
    mean_kw = annual_kwh / 8760 * (1.15 if kind.startswith("winter") else 0.85)
    P = np.zeros((N, T))
    for i in range(N):
        shift = rng.integers(-4, 5)                          # +/- 1 h
        noise = rng.lognormal(0, 0.35, T)
        P[i] = np.roll(s, shift) * noise * mean_kw * rng.uniform(0.7, 1.3)
    return P
Pw = households("winter_workday_from_noon", 12, 3500)
Ps = households("summer_weekend", 0, 3500)
np.savetxt(OUT / "p_house_winter_kw.csv", Pw, delimiter=",", fmt="%.4f")
np.savetxt(OUT / "p_house_summer_kw.csv", Ps, delimiter=",", fmt="%.4f")

# ---------- PV (summer day): 8 kWp on every second house, clear-sky bell, 70 % of kWp at noon
hours = np.arange(T) * DT
pv_unit = np.clip(np.cos((hours - 13.0) / 6.5 * np.pi / 2), 0, None) ** 1.5 * 0.70
has_pv = (np.arange(N) % 2 == 0).astype(int)
np.savetxt(OUT / "pv_per_kwp.csv", pv_unit[None, :], delimiter=",", fmt="%.4f")

# ---------- EV fleet: one EV per household available; order fixes who gets an EV at each penetration level
order = rng.permutation(N)
arr_h = np.clip(rng.normal(18.0, 1.5, N), 15.0, 23.0)          # winter workday: arrival home
dep_h = np.clip(rng.normal(7.0, 0.75, N), 5.5, 9.0) + 24        # next morning
km = np.clip(rng.lognormal(np.log(38), 0.5, N), 5, 150)
need_kwh = np.round(km * 0.22, 2)                               # 0.22 kWh/km in winter incl. charging losses
arr_step = np.round((arr_h - 12) / DT).astype(int) + 1          # 1-based for MATLAB
dep_step = np.round((dep_h - 12) / DT).astype(int)              # last step plugged in
summer_need = np.round(np.clip(rng.lognormal(np.log(10), 0.4, N), 3, 30), 2)
summer_arr = np.round(np.clip(rng.normal(17.5, 1.5, N), 14, 22) / DT).astype(int) + 1
fleet = pd.DataFrame({"house": np.arange(1, N + 1), "rank": np.argsort(order) + 1, "has_pv": has_pv,
                      "arr_step": arr_step, "dep_step": dep_step, "need_kwh": need_kwh,
                      "summer_need_kwh": summer_need, "summer_arr_step": summer_arr})
fleet.to_csv(OUT / "fleet.csv", index=False)
print("N", N, "winter house peak sum kW", Pw.sum(0).max().round(1), "mean EV need kWh", need_kwh.mean().round(2))
