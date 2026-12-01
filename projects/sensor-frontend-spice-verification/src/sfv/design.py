"""Design values of the sensor-interface board (SIB-1) front end and supply.

Every value here is either a chosen design value or a datasheet figure stated as an assumption
in docs/METHOD.md. The same values are used by the KiCad board and the firmware project.
"""
from __future__ import annotations

import math

# ---- supply -------------------------------------------------------------------------------
VIN_NOM = 5.0            # V, USB / bench supply
VIN_MIN = 4.75           # V, USB 2.0 minimum at the device (assumption)
LDO_VOUT = 3.3           # V, MCP1700-3302 class LDO
LDO_TOL = 0.02           # ±2 % output accuracy used as a worst-case assumption
LDO_DROPOUT_250MA = 0.350  # V, max dropout at 250 mA (datasheet class value, assumption)
LDO_RDO = LDO_DROPOUT_250MA / 0.250  # Ω, dropout modelled as a series resistance
LOAD_BUDGET_A = 0.015    # A, MCU 8 MHz + op-amp + sensors + status LED (budget)

# Schottky reverse-polarity diode, 1N5819-class SPICE parameters (commonly distributed model)
SCHOTTKY_MODEL = ".model DSCH D(IS=31.7u RS=0.051 N=1.373 CJO=110p M=0.35 EG=0.69 XTI=2 BV=40 IBV=1m)"

# ---- NTC divider (ratiometric to AVCC = LDO output) ----------------------------------------
R25 = 10e3               # Ω, NTC at 25 °C (0603 NTC, ±1 %)
B = 3380.0               # K, B25/85 (±1 %)
R_FIX = 10e3             # Ω, divider top resistor
T0 = 298.15

# ---- unity-gain Sallen–Key low-pass (buffer + anti-alias) ----------------------------------
SK_R1 = 15e3
SK_R2 = 15e3
SK_C1 = 1.5e-6           # feedback capacitor
SK_C2 = 680e-9           # capacitor to ground
OPAMP_GBW = 1e6          # Hz, MCP6001 class
OPAMP_A0 = 1e5           # open-loop DC gain (100 dB)
OPAMP_VOS_MAX = 4.5e-3   # V, max input offset at 25 °C (datasheet class value)

# ---- ADC pin network and converter ---------------------------------------------------------
R_ISO = 100.0            # Ω, op-amp output isolation
C_ADC = 10e-9            # F, charge reservoir at the ADC pin
ADC_BITS = 10
SUPPLY_DIV = (20e3, 10e3)  # VIN monitor divider (top, bottom) -> VIN/3 on ADC1


def ntc_r(t_c: float, r25: float = R25, b: float = B) -> float:
    return r25 * math.exp(b * (1.0 / (t_c + 273.15) - 1.0 / T0))


def ntc_t(r: float, r25: float = R25, b: float = B) -> float:
    return 1.0 / (1.0 / T0 + math.log(r / r25) / b) - 273.15


def divider_v(t_c: float, vref: float = LDO_VOUT, r_fix: float = R_FIX) -> float:
    r = ntc_r(t_c)
    return vref * r / (r + r_fix)


def code_to_temp(code: float, r_fix: float = R_FIX) -> float:
    """Firmware conversion: ratiometric ADC code -> temperature (nominal values)."""
    full = 2 ** ADC_BITS
    ratio = min(max(code / full, 1e-6), 1 - 1e-6)
    return ntc_t(r_fix * ratio / (1 - ratio))


def sk_fc_q(r1=SK_R1, r2=SK_R2, c1=SK_C1, c2=SK_C2):
    fc = 1.0 / (2 * math.pi * math.sqrt(r1 * r2 * c1 * c2))
    q = math.sqrt(r1 * r2 * c1 * c2) / (c2 * (r1 + r2))
    return fc, q
