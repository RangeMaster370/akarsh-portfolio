# Method and assumptions

## Firmware
- **Target**: ATmega328P on the internal 8 MHz RC oscillator, avr-gcc `-Os -Wall -Wextra -Werror`.
- **Drivers** (`hal.c`): UART 38400 8N1 (U2X); ADC with AVCC reference (ratiometric to the NTC divider), 125 kHz ADC clock, first conversion after a channel change discarded, 16-sample average for the NTC; polled TWI master at 100 kHz with a timeout on every wait, returning the failing TWI status (for example 0x20 = address NACK).
- **Self-test sequence** (`main.c`):
  1. *Supply*: ADC1 reads VIN/3; pass for 4.5–5.5 V.
  2. *Calibration record*: EEPROM 0x00–0x03 = magic 0x5A, signed offset in 0.01 °C, CRC-8; applied only when valid.
  3. *NTC*: ADC0 → Beta-equation temperature (R25 10 kΩ, B 3380 K, 10 kΩ divider); open/short codes rejected; pass for -20 to 100 °C.
  4. *TMP102*: configuration register must show 12-bit mode (0x60xx after reset), then temperature is read.
  5. *Cross-check*: NTC and TMP102 must agree within 2.00 °C.
  6. *EEPROM*: 8-byte pattern (55 AA 0F F0 00 FF 3C C3) written to the spare last page, read back and compared.
  Result line `RESULT PASS n/m`; status LED (PB0) on only when every test passes.

## Simulation harness (`sim/sibsim.c`)
- simavr ATmega328P core at 8 MHz with AVCC = AREF = 3.3 V.
- **ADC**: on every conversion trigger, ADC0 gets the NTC voltage and ADC1 gets VIN/3 (millivolts from the command line). The temperature sweep computes the NTC voltage with the nominal divider and a unity-gain buffer.
- **TMP102 model** (0x48): pointer register; temperature register built from the requested temperature (12-bit, 0.0625 °C/LSB, left aligned); configuration register 0x60A0.
- **24LC02 model** (0x50): 256 bytes, address pointer, 8-byte page wrap on writes, sequential reads; optional fault: bit 4 stuck at 0 in the last page.
- **Faults**: device absent (no ACK), stuck bit, NTC open (3.3 V) or short (0 V), input 4.2 V, sensors 5 °C apart, calibration CRC corrupted.

## Verification
- Host unit tests (gcc + ctypes) of `convert.c`: NTC conversion against a Python reference for every valid code; mid-scale = 25.00 °C; open/short rejection; VMON scaling; TMP102 datasheet register examples (25, -25, 127.9375 °C); CRC-8 check value; calibration record accept/reject.
- Simulation tests: nominal pass with LED on and the pattern stored; every fault fails exactly its expected tests; readings within 0.3 °C (NTC) and 0.07 °C (TMP102) over 0–85 °C; calibration offset applied; self-test under 200 ms.

## Interpreting the temperature error
The simulator's ADC converts millivolts to a code by scaling and truncation, so readings sit up to about one ADC count high in temperature (0.04–0.36 °C over -20 to 100 °C, largest where the NTC curve is flattest). Component tolerances are covered in the SPICE project's Monte Carlo, not here.

## Limits and next steps
No physical hardware, no interrupt-driven drivers, no low-power modes, no watchdog. Device models cover the registers used, not timing or clock stretching. Next: run on a built SIB-1 board, add a watchdog and interrupt-driven UART, and extend the EEPROM test to ACK polling instead of a fixed 5 ms wait.
