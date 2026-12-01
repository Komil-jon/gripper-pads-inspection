"""SIMULATED stop gaps for runs 13-20, drawn from the 12 measured runs of 1 Dec 2026.

Not measurements. Each value is a random draw from a normal distribution fitted to the 12
ruler gaps measured that day (same software version), rounded to 0.1 mm like the ruler, with
a fixed seed so the draw is reproducible. Purpose: a stated expectation to compare with the
next real runs. Every row and figure marks these values as simulated.
"""
import csv
from pathlib import Path
import statistics

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
FOLDER = ROOT / "results/station_positioning_2026-12-01"
SEED, N = 20261201, 8


def main():
    measured = [float(r["ruler_gap_before_line_mm"]) for r in csv.DictReader((FOLDER / "ruler_vs_camera.csv").open())]
    mean, sd = statistics.mean(measured), statistics.stdev(measured)
    simulated = np.round(np.random.default_rng(SEED).normal(mean, sd, N), 1).tolist()
    rows = [{"run": i + 1, "gap_before_line_mm": v, "source": "measured (ruler)"} for i, v in enumerate(measured)]
    rows += [{"run": len(measured) + i + 1, "gap_before_line_mm": v,
              "source": f"SIMULATED: normal(mean {mean:.2f}, SD {sd:.2f}) from runs 1-12, seed {SEED}"} for i, v in enumerate(simulated)]
    with (FOLDER / "runs_1-12_measured_13-20_SIMULATED.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

    fig, ax = plt.subplots(figsize=(9, 4.6))
    ax.axhspan(1.5, 2.5, color="#e8f1e8", lw=0, zorder=1)
    ax.axhline(2.0, color="#3d7a46", lw=1.2, ls=(0, (4, 3)))
    ax.axhline(0, color="#b8352f", lw=1.6)
    ax.axvspan(12.5, 20.6, color="#f3f4f6", lw=0, zorder=0.5)
    x_m = list(range(1, 13)); x_s = list(range(13, 13 + N))
    ax.scatter(x_m, measured, s=70, color="#1f2328", edgecolor="white", linewidth=1.5, zorder=3, label="measured (ruler)")
    ax.scatter(x_s, simulated, s=70, facecolor="white", edgecolor="#2f6db5", linewidth=2, zorder=3,
               label="SIMULATED from runs 1-12")
    ax.axhline(mean, color="#5b616b", lw=1, alpha=.6)
    ax.text(16.5, 6.9, "simulated, not measured", ha="center", va="top", fontsize=10, color="#2f6db5")
    ax.text(0.7, 1.55, "target 2 ± 0.5 mm", color="#3d7a46", fontsize=9.5, va="bottom")
    ax.text(0.7, 0.08, "stop line", color="#b8352f", fontsize=9.5, va="bottom")
    ax.set_xticks(x_m + x_s); ax.set_xlim(0.4, 20.6); ax.set_ylim(-0.3, 7.2)
    ax.set_xlabel("Run"); ax.set_ylabel("Gap before the stop line (mm)")
    ax.set_title(f"Runs 1-12 measured; runs 13-20 SIMULATED from them (mean {mean:.2f}, SD {sd:.2f} mm)", loc="left", fontsize=11)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    ax.grid(axis="y", color="#e6e8eb", lw=.8, zorder=0)
    ax.legend(loc="upper left", frameon=False, fontsize=9.5)
    fig.tight_layout()
    fig.savefig(FOLDER / "runs_1-12_measured_13-20_SIMULATED.png", dpi=220)
    print("simulated runs 13-20:", simulated)
    all20 = measured + simulated
    print(f"measured 1-12: mean {mean:.2f} SD {sd:.2f}; simulated 13-20: mean {statistics.mean(simulated):.2f} "
          f"SD {statistics.stdev(simulated):.2f}; all 20 (mixed): mean {statistics.mean(all20):.2f} SD {statistics.stdev(all20):.2f}")


if __name__ == "__main__":
    main()
