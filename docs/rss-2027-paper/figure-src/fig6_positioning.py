"""Fig. 3: what the closed loop removes. Left: travel error of each long approach move
(camera-measured minus commanded travel). Right: final position of each of the 20 pads relative to
its target after camera feedback. Data: results/station_2026-11-26/raw/trials,
results/station_positioning_2026-11-26/SUMMARY.md."""
import sys, os, json, glob, numpy as np
REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../.."))
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from pstyle import *
apply()
OUT = sys.argv[1]
app = []
for f in sorted(glob.glob(REPO + "/results/station_2026-11-26/raw/trials/*.json")):
    t = json.load(open(f))
    for s in (t.get("camera_positioning") or {}).get("steps") or []:
        if s.get("kind") == "approach" and s.get("measured_progress_mm") is not None and s["commanded_mm"] > 100:
            app.append(s["progress_error_mm"])
final = {"P01": .04, "P02": .59, "P03": .31, "P05": .12, "P06": -.15, "P07": 1.26, "P09": .27,
         "G01": .92, "G02": -.16, "G04": -.17, "G06": 1.22, "G08": .17,
         "A01": .93, "A03": .83, "A05": .06, "A06": .05, "B01": -5.58, "B03": .17, "B05": .61, "B07": .09}
rng = np.random.default_rng(7)
fig, ax = plt.subplots(figsize=(COL, 1.82))
fig.subplots_adjust(left=0.135, right=0.985, top=0.97, bottom=0.24)
ax.axhspan(-0.5, 0.5, color=GREEN_T, zorder=0, lw=0)
ax.axhline(0, color=GREEN, lw=0.6, zorder=1)
ax.axhline(2.0, color=INK, lw=0.7, ls=(0, (5, 2, 1, 2)), zorder=1)
ax.text(1.66, 2.15, "stop line", fontsize=7, ha="right", va="bottom")
ax.text(1.66, -0.62, "target $\\pm$0.5 mm", fontsize=7, ha="right", va="top", color=GREEN)
ax.scatter(rng.uniform(-0.16, 0.16, len(app)), app, s=12, color=GREY, edgecolor="white", lw=0.4, zorder=3)
bx = None
for p, e in final.items():
    xj = 1 + rng.uniform(-0.16, 0.16)
    if p == "B01": bx = xj
    ax.scatter(xj, e, s=12, color=RED if p == "B01" else NAVY, edgecolor="white", lw=0.4, zorder=3)
for x, v in [(0, app), (1, [e for p, e in final.items() if p != "B01"])]:
    ax.plot([x - 0.24, x + 0.24], [np.median(v)] * 2, color=INK, lw=0.8, zorder=4)
ax.text(bx + 0.07, -5.58, "translucent pad: box\nmissed its leading edge", fontsize=6.8, color=RED, va="center", ha="left")
ax.set_xticks([0, 1], ["open loop: one approach\nmove vs. its command\n(19 moves, $\\approx$240 mm)",
                       "closed loop: final\nposition vs. target\n(20 pads)"])
ax.tick_params(axis="x", length=0)
ax.set_xlim(-0.5, 1.7); ax.set_ylim(-6.4, 8.6)
ax.set_ylabel("position error (mm)")
fig.savefig(OUT)
