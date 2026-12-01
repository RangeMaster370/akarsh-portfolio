# SIB-1 bring-up firmware in C, tested in simulation

C firmware for the ATmega328P on the SIB-1 sensor-interface board (see the KiCad and SPICE companion projects) that tests the board's components at bring-up and reports over UART. It is run, unchanged, on the simavr AVR simulator with C models of the board: the NTC front end and supply monitor on the ADC, a TMP102 temperature sensor and a 24LC02 EEPROM on I²C. Faults are injected in the models to check that each self-test catches the failure it is meant to catch.

| Question | Method | Result (see `results/REPORT.md`) |
|---|---|---|
| Does the firmware pass on a healthy board? | simavr run with nominal inputs | 5/5 tests pass, status LED on, 116 ms of simulated time |
| Does each self-test catch its fault? | 8 injected faults (missing devices, stuck EEPROM bit, NTC open/short, low input, sensor mismatch, corrupted calibration) | 8/8 fail exactly the expected tests; LED off |
| How accurate is the NTC reading? | sweep -20 to 100 °C through the simulated ADC | within 0.26 °C over 0–85 °C (simulator ADC quantisation) |
| Is the conversion code right? | `convert.c` compiled for the host, compared with a Python reference over every ADC code | max 0.005 °C difference; CRC-8 check value 0xF4 |
| How big is it? | `avr-size` | 4474 B flash (13.7 %), 244 B RAM (11.9 %) |

## Run

```sh
# avr-gcc, avr-libc, gcc, make and libelf; simavr built from source:
git clone https://github.com/buserror/simavr.git ~/tools/simavr-src/simavr
make -C ~/tools/simavr-src/simavr/simavr RELEASE=1 libsimavr
python3 -m unittest discover -s tests -v
python3 src/run_all.py            # builds firmware + simulator, regenerates results/
```

## Structure

```
firmware/main.c     self-test sequence and UART report
firmware/hal.c      UART, ADC (AVCC reference, averaging) and polled TWI master with timeouts
firmware/convert.c  NTC, VMON and TMP102 conversions, CRC-8 calibration record (host-testable)
sim/sibsim.c        simavr harness: ADC injection, TMP102 and 24LC02 models, fault switches, UART capture
src/run_all.py      temperature sweep, fault matrix, sizes, plots, summary.json, REPORT.md
tests/              7 host unit tests of convert.c and 5 simulation tests
```

## Scope

Simulation only; the firmware has not run on a physical board. The device models implement the register behaviour the firmware uses (TMP102 pointer, temperature and configuration registers; 24LC02 byte addressing with 8-byte page wrap), not full datasheet timing. simavr is built from source because the packaged 1.6 release reports a data-ACK status instead of an address-ACK after SLA+W, which master fixes.
