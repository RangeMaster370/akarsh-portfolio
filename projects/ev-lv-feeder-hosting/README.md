# EV charging in a low-voltage network: how many cars fit, and which charging strategy helps

A load-flow study of one German-style low-voltage network: a 400 kVA transformer feeding four radial cable feeders with 128 households. It asks how many households can own an electric car before the network breaks a limit, and how much four charging strategies change that number. Built in December 2026 as a practice project in MATLAB. It is not employer work.

**Not done:** no real grid or metering data, no unbalance between the three phases, no protection or short-circuit study, no DIgSILENT PowerFactory model. All demand, EV and PV profiles are synthetic (see `docs/METHOD.md`).

## What it does

- Load flow written from scratch in MATLAB: backward/forward sweep for radial networks (`matlab/loadflow_bfs.m`), run for every 15-minute step of a day.
- Network: 20/0.4 kV transformer, 400 kVA, uk = 4 %; four NAYY 4x150 SE feeders of 300, 450, 600 and 750 m with 32 house connections each.
- Winter workday with 0 to 100 % of households owning an 11 kW wallbox, four strategies:
  1. Uncontrolled: charge at full power from arrival.
  2. Smart charging (valley filling): each car fills the lowest-loaded hours before it leaves.
  3. Section 14a EnWG dimming: cars charge at full power, but in any step that would break a limit the operator dims every charging car to the guaranteed 4.2 kW.
  4. V2G peak shaving: plugged-in cars feed up to 7 kW and 8 kWh back during the evening peak (17:00 to 22:00) and recharge the energy at night.
- Summer weekend with 8 kWp rooftop PV on half the houses: evening charging against PV-following charging (10:00 to 16:00).
- Limits checked: voltage at every connection at least 0.90 p.u. (EN 50160), transformer and cable loading at most 100 %, every car fully charged by departure.

## Results (from `results/*.csv`)

**Winter workday: largest EV share within all limits**

| Strategy | EV share within limits | At 100 % EVs: peak transformer loading | Lowest voltage |
|---|---|---|---|
| Uncontrolled | 70 % | 119.5 % | 0.896 p.u. |
| Smart charging (valley filling) | 100 % | 38.1 % | 0.963 p.u. |
| §14a EnWG dimming (4.2 kW) | 100 % | 92.8 % | 0.928 p.u. |
| V2G peak shaving | 100 % | 44.1 % | 0.963 p.u. |

- Uncontrolled charging first breaks the transformer limit (105.8 % at 80 % EVs); the voltage limit follows at 90 %.
- §14a dimming keeps the network within limits at every EV share, and every car was still full by its departure time.
- Smart charging does not raise the transformer peak at all, because night-time valleys absorb all charging. It assumes a perfect forecast and central coordination, so it is an upper bound.

![Winter hosting capacity](results/winter_hosting.png)

**Summer weekend with PV on half the roofs (100 % EVs)**

| Charging | Highest voltage | Energy fed back to the MV grid | PV energy used inside the network |
|---|---|---|---|
| Evening (after 17:30 on average) | 1.037 p.u. | 1,568 kWh | 39.5 % |
| PV-following (10:00 to 16:00) | 1.026 p.u. | 509 kWh | 80.4 % |

## Validation

- `python/validate_pandapower.py` rebuilds the same network in pandapower (Newton-Raphson) for the worst 15-minute step of the "uncontrolled, 50 % EVs" case: largest voltage difference 0.000004 p.u., largest cable-current difference 0.002 A.
- `tests/test_core.m` checks the load flow against the closed-form two-node solution and checks that every schedule delivers the energy asked for, keeps to 11 kW and only charges while the car is plugged in.

## Run

```
python3 python/make_inputs.py          # writes the seeded input data to data/ (already included)
matlab -batch "run('matlab/run_all.m')"   # or in GNU Octave: octave --eval "cd matlab; run_all"  (about 1 minute)
python3 python/validate_pandapower.py  # pip install pandapower
python3 python/make_figures.py
```

See `docs/METHOD.md` for the model, assumptions and limits.
