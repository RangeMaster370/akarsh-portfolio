# Sensor front-end SPICE verification (SIB-1)

Stage-by-stage ngspice verification of the analog front end and supply of SIB-1, a small sensor-interface board (see the companion KiCad and firmware projects). The circuit is broken into four functional stages: (1) reverse-polarity Schottky and 3.3 V LDO, (2) ratiometric NTC divider, (3) unity-gain Sallen–Key low-pass buffer, (4) isolation resistor and ADC-pin capacitor. Each stage is simulated in ngspice, checked against a hand calculation and used to justify a component choice.

| Question | Method | Result (see `results/REPORT.md`) |
|---|---|---|
| Does the buffer reproduce the divider? | ngspice `.op` vs divider equation, -20…100 °C | max 0.03 mV difference |
| What resolution does a 10-bit ADC give? | ADC code per °C from the transfer | 0.10 °C/count at 25 °C, 0.32 °C/count worst at 85 °C |
| Does the filter reject 50 Hz? | `.ac` at -20, 25, 100 °C | f-3dB 9.4 Hz and -29.6 dB at 50 Hz (25 °C) |
| How fast does a reading settle? | `.tran` 100 mV step | 0.5 LSB after 108 ms, 5.4 % overshoot |
| Is there LDO headroom on USB? | supply `.op` sweep, Schottky + LDO | 0.77 V above dropout at 4.75 V, 250 mA |
| Which tolerances matter? | 400-run Monte Carlo per configuration | ratiometric reference cuts worst p95 error from 1.68 °C to 1.10 °C; 0.1 % divider resistor adds little |

## Run

```sh
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt          # plus ngspice on PATH
python -m unittest discover -s tests -v
python src/run_all.py                    # regenerates results/ (about 4 min, Monte Carlo dominates)
```

## Structure

```
src/sfv/design.py   design values and datasheet-class assumptions (single source)
src/sfv/spice.py    netlists per stage, op-amp macro model, ngspice batch runner
src/sfv/studies.py  DC, AC, transient, supply and Monte Carlo studies
src/run_all.py      runs everything, writes results/ (CSV, SVG, summary.json, REPORT.md, manifest.json)
tests/              11 numerical checks
docs/METHOD.md      models, assumptions, verification and limits
```

## Scope

Simulation only. Component parameters are datasheet-class values stated as assumptions; the op-amp is a single-pole macro model, the LDO a behavioural regulator with a dropout resistance, and the Schottky uses a commonly distributed 1N5819-class model. No bench measurements are claimed.
