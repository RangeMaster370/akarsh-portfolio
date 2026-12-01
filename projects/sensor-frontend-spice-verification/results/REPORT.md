# Results report

ngspice simulations of the SIB-1 design values in src/sfv/design.py; component parameters are datasheet-class assumptions (docs/METHOD.md), not bench measurements.

## Stage results

| Stage | Check | Result |
|---|---|---|
| 1 Supply | Lowest input still regulating at 15 mA | 3.55 V |
| 1 Supply | LDO headroom above dropout at 4.75 V, 250 mA | 0.77 V |
| 2 Divider | SPICE vs hand calculation | max 0.029 mV |
| 2-4 Chain | Resolution 0-85 °C (worst) | 0.323 °C/count |
| 3 Filter | f-3dB at 25 °C (hand calc ideal source 10.5 Hz) | 9.43 Hz |
| 3 Filter | Gain at 50 Hz, 25 °C | -29.6 dB |
| 3-4 Step | Settling to 0.5 LSB | 108 ms |

## Monte Carlo (95th percentile |error|, worst temperature)

| Configuration | Worst p95 |
|---|---|
| 1 % R_fix, ratiometric | 1.10 °C |
| 0.1 % R_fix, ratiometric | 1.10 °C |
| 0.1 % R_fix, fixed 3.3 V reference | 1.68 °C |
| 0.1 % R_fix, ratiometric, zero offset | 0.87 °C |
