"""SVG figures (900 x 460 px, light background) in the portfolio style."""
from __future__ import annotations

import re
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

BG, NAVY, TEAL, WARM, GREY, RED = "#FBFCFD", "#172D49", "#2F7F91", "#C8742F", "#7D8C96", "#A23B3B"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.edgecolor": "#B9C6CF",
                     "axes.labelcolor": NAVY, "xtick.color": "#3D4B55", "ytick.color": "#3D4B55",
                     "axes.titlecolor": NAVY, "axes.titlesize": 13, "svg.hashsalt": "sfv"})


def _fig():
    fig, ax = plt.subplots(figsize=(9, 4.6), dpi=100, facecolor=BG)
    ax.set_facecolor(BG)
    ax.grid(color="#DCE3EA", linewidth=0.8)
    ax.spines[["top", "right"]].set_visible(False)
    return fig, ax


def _save(fig, path):
    fig.tight_layout()
    fig.savefig(path, format="svg", facecolor=BG, metadata={"Date": None})
    plt.close(fig)
    text = Path(path).read_text()
    Path(path).write_text(re.sub(r'width="[\d.]+pt" height="[\d.]+pt"', 'width="900" height="460"', text, count=1))


def transfer(df, path):
    fig, ax = _fig()
    ax.plot(df.temp_c, df.adc_code, color=NAVY, lw=2, marker="o", ms=3.5, label="ADC code (ngspice operating point)")
    ax.set_xlabel("NTC temperature (°C)")
    ax.set_ylabel("10-bit ADC code", color=NAVY)
    ax2 = ax.twinx()
    ax2.plot(df.temp_c, df.quantisation_c, color=TEAL, lw=1.8, ls="--", label="temperature per count")
    ax2.set_ylabel("°C per ADC count", color=TEAL)
    ax2.spines[["top"]].set_visible(False)
    h1, l1 = ax.get_legend_handles_labels()
    h2, l2 = ax2.get_legend_handles_labels()
    ax.legend(h1 + h2, l1 + l2, frameon=False, loc="upper center")
    ax.set_title("Stage 2-4 transfer: NTC divider, Sallen-Key buffer, ADC")
    _save(fig, path)


def bode(ac, metrics, path):
    fig, ax = _fig()
    for (t, g), c in zip(ac.groupby("temp_c"), (NAVY, TEAL, WARM)):
        m = metrics[f"{t:g}"]
        ax.semilogx(g.freq_hz, g.gain_db, color=c, lw=1.8,
                    label=f"{t:g} °C: f-3dB {m['f3db_hz']:.1f} Hz, 50 Hz {m['gain_50hz_db']:.1f} dB")
    ax.axvline(50, color=RED, lw=1, ls=":")
    ax.text(55, -8, "50 Hz mains", color=RED, fontsize=9)
    ax.axhline(-3, color=GREY, lw=1, ls="--")
    ax.set_ylim(-80, 5)
    ax.set_xlabel("Frequency (Hz)")
    ax.set_ylabel("Gain to ADC pin (dB)")
    ax.legend(frameon=False, loc="lower left")
    ax.set_title("Stage 3 AC response: source impedance of the divider shifts the corner")
    _save(fig, path)


def monte_carlo(stats, temps, path):
    fig, ax = _fig()
    cols = (WARM, NAVY, RED, TEAL)
    for (cfg, s), c in zip(stats.items(), cols):
        y = [s[f"{t:g}C"]["p95_abs_error_c"] for t in temps]
        ax.plot(temps, y, color=c, lw=1.8, marker="o", ms=4, label=cfg)
    ax.set_xlabel("Temperature (°C)")
    ax.set_ylabel("95th percentile |error| (°C)")
    ax.legend(frameon=False, loc="upper left")
    ax.set_title("Monte Carlo tolerance stack-up of the temperature reading")
    _save(fig, path)


def supply(df, path):
    fig, ax = _fig()
    for (il, g), c in zip(df.groupby("load_a"), (NAVY, WARM)):
        ax.plot(g.vin, g.v_out, color=c, lw=1.8, label=f"3.3 V rail, {il * 1e3:g} mA")
        ax.plot(g.vin, g.v_ldo_in, color=c, lw=1.2, ls="--", label=f"LDO input after Schottky, {il * 1e3:g} mA")
    ax.axvline(4.75, color=RED, lw=1, ls=":")
    ax.text(4.77, 3.0, "USB minimum 4.75 V", color=RED, fontsize=9)
    ax.set_xlabel("Input voltage (V)")
    ax.set_ylabel("Voltage (V)")
    ax.legend(frameon=False, loc="upper left", fontsize=9)
    ax.set_title("Stage 1 supply: reverse-polarity Schottky and LDO headroom")
    _save(fig, path)


def step(df, metrics, path):
    fig, ax = _fig()
    ax.plot(df.time_s * 1e3, df.v_adc, color=NAVY, lw=1.8, label="ADC pin voltage")
    ax.axvline(10 + metrics["settle_half_lsb_ms"], color=TEAL, lw=1, ls="--",
               label=f"settled to 0.5 LSB after {metrics['settle_half_lsb_ms']:.0f} ms")
    ax.set_xlabel("Time (ms)")
    ax.set_ylabel("V")
    ax.legend(frameon=False, loc="lower right")
    ax.set_title("Stage 3-4 step response (100 mV step at 25 °C)")
    _save(fig, path)
