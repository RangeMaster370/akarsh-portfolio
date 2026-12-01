"""SVG figures (900 x 460 px, light background) in the portfolio style."""
import re
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.colors import ListedColormap  # noqa: E402

BG, NAVY, TEAL, WARM, GREY, RED = "#FBFCFD", "#172D49", "#2F7F91", "#C8742F", "#7D8C96", "#A23B3B"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.edgecolor": "#B9C6CF",
                     "axes.labelcolor": NAVY, "xtick.color": "#3D4B55", "ytick.color": "#3D4B55",
                     "axes.titlecolor": NAVY, "axes.titlesize": 13, "svg.hashsalt": "sibfw"})


def _fig():
    fig, ax = plt.subplots(figsize=(9, 4.6), dpi=100, facecolor=BG)
    ax.set_facecolor(BG)
    ax.spines[["top", "right"]].set_visible(False)
    return fig, ax


def _save(fig, path):
    fig.tight_layout()
    fig.savefig(path, format="svg", facecolor=BG, metadata={"Date": None})
    plt.close(fig)
    t = Path(path).read_text()
    Path(path).write_text(re.sub(r'width="[\d.]+pt" height="[\d.]+pt"', 'width="900" height="460"', t, count=1))


def sweep(rows, path):
    fig, ax = _fig()
    ax.grid(color="#DCE3EA", linewidth=0.8)
    t = [r["temp_c"] for r in rows]
    ax.plot(t, [r["ntc_error_c"] for r in rows], color=NAVY, lw=1.8, marker="o", ms=4,
            label="NTC path: firmware reading − injected temperature")
    ax.plot(t, [r["fw_tmp102_c"] - r["temp_c"] for r in rows], color=TEAL, lw=1.6, marker="s", ms=3.5,
            label="TMP102 path: firmware reading − model temperature")
    ax.axhline(0, color=GREY, lw=1)
    for r in rows:
        if not r["all_pass"]:
            ax.axvspan(r["temp_c"] - 2.5, r["temp_c"] + 2.5, color=RED, alpha=0.07, lw=0)
    ax.text(t[-1], -0.07, "shaded: reading outside the -20 to 100 °C window", color=RED, fontsize=8.5, ha="right")
    ax.set_xlabel("Injected temperature (°C)")
    ax.set_ylabel("Error (°C)")
    ax.set_ylim(-0.1, max(r["ntc_error_c"] for r in rows) * 1.45)
    ax.legend(frameon=False, loc="upper center", ncol=1)
    ax.set_title("Firmware temperature readings in simavr, -20 to 100 °C")
    _save(fig, path)


def fault_matrix(matrix, tests, path):
    fig, ax = _fig()
    grid = [[1 if m["results"].get(k) else 0 for k in tests] for m in matrix]
    ax.imshow(grid, cmap=ListedColormap([RED, TEAL]), aspect="auto", vmin=0, vmax=1)
    for i, m in enumerate(matrix):
        for j, k in enumerate(tests):
            ax.text(j, i, "PASS" if m["results"].get(k) else "FAIL", ha="center", va="center",
                    color="white", fontsize=8.5, fontweight="bold")
    ax.set_xticks(range(len(tests)), [t.upper() for t in tests])
    ax.set_yticks(range(len(matrix)),
                  [m["scenario"] + ("  ✓" if m["detected_as_expected"] else "  ✗") for m in matrix])
    ax.tick_params(length=0)
    ax.spines[:].set_visible(False)
    ax.set_title("Injected faults vs self-test results (✓ = failed exactly the expected tests)")
    _save(fig, path)


def flash(modules, size, path):
    fig, ax = _fig()
    ax.grid(axis="x", color="#DCE3EA", linewidth=0.8)
    names = list(modules)
    ax.barh(names, [modules[n] for n in names], color=[NAVY, TEAL, WARM][: len(names)])
    for i, n in enumerate(names):
        ax.text(modules[n] + 30, i, f"{modules[n]} B", va="center", fontsize=9, color=NAVY)
    ax.set_xlabel("Flash bytes per module (compiled separately, -Os)")
    ax.set_title(f"Linked image: {size['flash_bytes']} B flash ({size['flash_pct']} %), "
                 f"{size['ram_bytes']} B RAM ({size['ram_pct']} %) of ATmega328P")
    ax.invert_yaxis()
    _save(fig, path)
