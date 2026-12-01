"""Ruler gaps of the 12 look-then-move runs on 1 Dec 2026, three views.

(a) As measured by ruler (gap from the pad's leading edge to the stop line; target 2 mm).
(b) Estimated with the corrected final move: each run's gap minus the amount its final move
    was shortened by the learnt travel ratio (from the trial record). An estimate, not a
    measurement; fresh runs with the corrected software are the check.
(c) Constant offset removed: (b) minus its mean offset from the target, showing only the
    run-to-run scatter (repeatability). Not a measured stopping error.
"""
import csv
from pathlib import Path
import statistics

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[2]
FOLDER = ROOT / "results/station_positioning_2026-12-01"
INK, MUTED, GRID, BLUE, GREEN, ZONE, RED = "#1f2328", "#5b616b", "#e6e8eb", "#2f6db5", "#3d7a46", "#e8f1e8", "#b8352f"

rows = list(csv.DictReader((FOLDER / "ruler_vs_camera.csv").open()))
runs = [int(r["run"]) for r in rows]
measured = [float(r["ruler_gap_before_line_mm"]) for r in rows]
fixed = [m - float(r["final_shortened_by_mm"]) for m, r in zip(measured, rows)]
offset = statistics.mean(fixed) - 2.0
centred = [f - offset for f in fixed]

fig, axes = plt.subplots(1, 3, figsize=(15, 4.8), sharey=True)
views = [(measured, INK, "(a) As measured (ruler)"),
         (fixed, BLUE, "(b) Final-move shortening removed (estimate)"),
         (centred, GREEN, f"(c) Constant offset removed ({offset:+.2f} mm)")]
for ax, (values, colour, title) in zip(axes, views):
    ax.axhspan(1.5, 2.5, color=ZONE, lw=0, zorder=0)
    ax.axhline(2.0, color=GREEN, lw=1.2, ls=(0, (4, 3)), zorder=1)
    ax.axhline(0.0, color=RED, lw=1.6, zorder=1)
    ax.scatter(runs, values, s=70, color=colour, edgecolor="white", linewidth=1.5, zorder=3)
    mean, sd = statistics.mean(values), statistics.stdev(values)
    ax.axhline(mean, color=colour, lw=1.2, alpha=.6, zorder=2)
    ax.text(12.6, mean, f"mean {mean:.2f}\nSD {sd:.2f}", color=colour, fontsize=10, va="center", ha="left")
    ax.set_title(title, loc="left", fontsize=11.5, color=INK, pad=8)
    ax.set_xticks(runs)
    ax.set_xlim(0.4, 14.6)
    ax.set_xlabel("Run", color=MUTED)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(MUTED)
    ax.tick_params(colors=MUTED)
    ax.grid(axis="y", color=GRID, lw=.8, zorder=0)
axes[0].set_ylabel("Gap before the stop line (mm)", color=INK, fontsize=11)
axes[0].set_ylim(-0.4, 7.2)
axes[0].text(0.6, 0.1, "stop line", color=RED, fontsize=9.5, va="bottom")
axes[0].text(0.6, 2.55, "target 2 ± 0.5 mm", color=GREEN, fontsize=9.5, va="bottom")
fig.tight_layout()
fig.savefig(FOLDER / "ruler_three_views.png", dpi=250)
fig.savefig(FOLDER / "ruler_three_views.svg")
print(f"measured {statistics.mean(measured):.2f}±{statistics.stdev(measured):.2f}; shortening removed "
      f"{statistics.mean(fixed):.2f}±{statistics.stdev(fixed):.2f}; offset {offset:+.2f}")
