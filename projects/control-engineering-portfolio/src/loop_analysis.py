"""Linear loop analysis of the baseline sampled-PID design (continuous-time approximation).

Ignores actuator saturation and the 10 ms sample-and-hold (about 5 ms equivalent delay,
small against the computed delay margin). Run: python src/loop_analysis.py
"""
import json
import numpy as np

W, Z = 4.0, 0.7                       # plant natural frequency (rad/s) and damping
KP, KI, KD, TAU = 1.8, 1.2, 0.22, 0.05  # baseline gains and derivative filter


def loop(omega):
    s = 1j * omega
    plant = W**2 / (s**2 + 2 * Z * W * s + W**2)
    pid = KP + KI / s + KD * s / (TAU * s + 1)
    return pid * plant


def analyse():
    omega = np.logspace(-2, 3, 200_000)
    L = loop(omega)
    mag, phase = np.abs(L), np.unwrap(np.angle(L)) * 180 / np.pi
    i = int(np.argmin(np.abs(mag - 1)))
    pm = 180 + phase[i]
    crossings = np.where(np.diff(np.sign(phase + 180)))[0]
    # characteristic polynomial: s(tau s+1)(s^2+2zws+w^2) + w^2((kp tau+kd)s^2+(kp+ki tau)s+ki)
    char = np.polyadd(np.polymul(np.polymul([1, 0], [TAU, 1]), [1, 2 * Z * W, W**2]),
                      np.polymul([KP * TAU + KD, KP + KI * TAU, KI], [W**2]))
    poles = np.roots(char)
    return {
        "crossover_rad_s": float(omega[i]),
        "phase_margin_deg": float(pm),
        "gain_margin": "infinite (no -180 deg crossing)" if len(crossings) == 0
                       else float(20 * np.log10(1 / mag[crossings[0]])),
        "delay_margin_s": float(np.deg2rad(pm) / omega[i]),
        "closed_loop_poles": [[float(p.real), float(p.imag)] for p in poles],
        "slowest_pole_time_constant_s": float(1 / min(abs(p.real) for p in poles)),
    }


if __name__ == "__main__":
    print(json.dumps(analyse(), indent=2))
