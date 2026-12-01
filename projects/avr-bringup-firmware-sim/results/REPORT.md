# Results report

simavr (built from source) running the avr-gcc firmware with C models of the SIB-1 sensors and EEPROM; inputs are nominal-part voltages, not measurements.

Firmware: 4474 B flash (13.7 %), 244 B RAM (11.9 %); self-test 116.3 ms simulated.

Temperature sweep -20 to 100 °C: max NTC error 0.26 °C over 0-85 °C.

## Fault matrix

| Scenario | Failed tests | Expected | Status LED |
|---|---|---|---|
| nominal 25 °C | none | none | on |
| TMP102 missing (no ACK) | tmp102, xcheck | tmp102, xcheck | off |
| EEPROM missing (no ACK) | eeprom | eeprom | off |
| EEPROM bit 4 stuck at 0 | eeprom | eeprom | off |
| NTC open circuit | ntc, xcheck | ntc, xcheck | off |
| NTC short circuit | ntc, xcheck | ntc, xcheck | off |
| Input low (4.2 V) | supply | supply | off |
| Sensors disagree by 5 °C | xcheck | xcheck | off |
| Calibration CRC corrupted | none | none | on |
