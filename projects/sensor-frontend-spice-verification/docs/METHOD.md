# Method and assumptions

## Model
SIB-1 front end, split into functional stages:

1. **Supply**: 4.75–5.5 V input → Schottky (reverse-polarity protection, 1N5819-class SPICE model) → 3.3 V LDO (behavioural: `min(3.3 V, Vin − R_do·I)`, R_do = 0.35 V / 250 mA) → load.
2. **Sensor divider**: 10 kΩ NTC (B25/85 = 3380 K) to ground, 10 kΩ to AVCC. AVCC is also the ADC reference, so the reading is ratiometric.
3. **Buffer and anti-alias filter**: unity-gain Sallen–Key, R1 = R2 = 15 kΩ, C1 = 1.5 µF, C2 = 680 nF (hand calculation: fc = 10.5 Hz, Q = 0.74 with an ideal source). Op-amp macro model: A0 = 100 dB, GBW = 1 MHz, single pole, rail-limited output, input offset as a parameter.
4. **ADC pin**: 100 Ω isolation, 10 nF reservoir capacitor, 10-bit ADC referenced to AVCC.

## Data and parameters (assumptions, datasheet-class values)
| Parameter | Value | Use |
|---|---|---|
| NTC R25 / B tolerance | ±1 % / ±1 % | Monte Carlo |
| Divider resistor | ±1 % or ±0.1 % | Monte Carlo comparison |
| LDO output accuracy | ±2 % | Monte Carlo (matters only with a fixed reference) |
| Op-amp input offset | uniform within ±4.5 mV | Monte Carlo |
| USB minimum input | 4.75 V | headroom check |
| Load budget | 15 mA (MCU, op-amp, sensors, LED) and 250 mA (LDO maximum) | supply sweep |

## Studies
- **DC transfer**: `.op` at 5 °C steps from −20 to 100 °C; ADC code, back-converted temperature (firmware formula) and °C per count.
- **AC**: `.ac` 0.1 Hz–10 kHz at −20, 25 and 100 °C; −3 dB corner, 50 Hz attenuation, peaking. The divider's Thevenin resistance (0.9–8.8 kΩ) adds to R1, so the corner moves with temperature.
- **Transient**: 100 mV step at 25 °C; settling to 0.5 LSB (1.6 mV) and overshoot.
- **Supply**: input swept 3.5–5.5 V at 15 mA and 250 mA; lowest input in regulation, Schottky drop and headroom above dropout at 4.75 V.
- **Monte Carlo**: 400 runs per configuration at 0, 25, 60 and 85 °C, one ngspice session with `alterparam`; temperature read back with the nominal firmware formula; 95th-percentile absolute error.

## Verification (tests/test_stages.py)
NTC model round trip; Sallen–Key design targets; mid-scale code = 25 °C; SPICE DC equals the divider equation within 0.1 mV; offset shifts the output by |Vos|; AC corner within 5 % of the hand calculation for a low source impedance and below −25 dB at 50 Hz; corner falls as source impedance rises; regulation at 4.75 V, 250 mA; step settles within 200 ms with < 10 % overshoot; ratiometric beats fixed reference in Monte Carlo.

## Engineering decisions supported by the results
- **Ratiometric reference**: using AVCC for both divider and ADC removes the LDO tolerance from the reading (worst p95 error 1.10 °C vs 1.68 °C with a fixed 3.3 V reference).
- **1 % divider resistor is enough**: 0.1 % improves the 25 °C p95 error only from 0.41 to 0.31 °C because NTC tolerance dominates at the range ends.
- **Op-amp offset**: a zero-offset amplifier would lower the worst p95 error from 1.10 to 0.87 °C; a one-point calibration in firmware is the cheaper option.
- **Filter corner**: accepted to move between 8.5 and 10.7 Hz with temperature; 50 Hz rejection stays better than −27 dB.

## Limits and next steps
Macro models only (no vendor op-amp or LDO models, no temperature drift of the electronics, no PCB parasitics). The ADC sample-and-hold is not modelled; the 10 nF reservoir is sized by rule of thumb (≥ 1000 × the AVR's 14 pF sample capacitor). Next: vendor models, drift over board temperature, and bench measurements on a built board.
