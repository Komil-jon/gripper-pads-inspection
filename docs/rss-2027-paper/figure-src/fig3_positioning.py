"""Fig. 3: what the closed loop removes. Left: travel error of each long approach move
(camera-measured travel minus commanded travel). Right: final position of each of the
20 pads relative to its target after camera feedback. Data: results/station_2026-11-26/raw/trials,
results/station_positioning_2026-11-26/SUMMARY.md."""
import sys, os, json, glob, numpy as np
REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../.."))
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from pstyle import *
apply()
OUT = sys.argv[1]
MATOF = {"P": "PLA", "G": "Grey resin", "A": "Flexible 80A", "B": "Flexible 50A"}
app = []
for f in sorted(glob.glob(REPO + "/results/station_2026-11-26/raw/trials/*.json")):
    t = json.load(open(f))
    for s in (t.get("camera_positioning") or {}).get("steps") or []:
        if s.get("kind") == "approach" and s.get("measured_progress_mm") is not None and s["commanded_mm"] > 100:
            app.append((MATOF[t["specimen"][0]], s["progress_error_mm"]))
final = {"P01": .04, "P02": .59, "P03": .31, "P05": .12, "P06": -.15, "P07": 1.26, "P09": .27,
         "G01": .92, "G02": -.16, "G04": -.17, "G06": 1.22, "G08": .17,
         "A01": .93, "A03": .83, "A05": .06, "A06": .05, "B01": -5.58, "B03": .17, "B05": .61, "B07": .09}
rng = np.random.default_rng(3)
fig, ax = plt.subplots(figsize=(COL, 2.25))
fig.subplots_adjust(left=0.14, right=0.985, top=0.97, bottom=0.215)
ax.axhspan(-0.5, 0.5, color="#E4EFE8", zorder=0, lw=0)
ax.axhline(0, color=GREEN, lw=0.6, zorder=1)
ax.axhline(2.0, color=INK, lw=0.7, ls=(0, (5, 2, 1, 2)), zorder=1)
ax.text(1.62, 2.12, "stop line", fontsize=7, ha="right", va="bottom")
ax.text(1.62, -0.62, "target $\\pm$0.5 mm", fontsize=7, ha="right", va="top", color=GREEN)
seen = set()
for m, e in app:
    ax.scatter(rng.uniform(-0.17, 0.17), e, s=11, color=MAT[m], edgecolor="white", lw=0.4, zorder=3,
               label=m if m not in seen else None); seen.add(m)
for p, e in final.items():
    ax.scatter(1 + rng.uniform(-0.17, 0.17), e, s=11, color=MAT[MATOF[p[0]]], edgecolor="white", lw=0.4, zorder=3)
ax.annotate("translucent pad:\nbox missed its edge", xy=(1.0, -5.58), xytext=(0.42, -4.6), fontsize=6.8,
            color=MUTED, va="center", arrowprops=dict(arrowstyle="-", color=LEADER, lw=0.5))
ax.set_xticks([0, 1], ["open loop: one approach\nmove, error vs command\n(19 moves, $\\approx$240 mm)",
                       "closed loop: final\nposition vs target\n(20 pads)"])
ax.tick_params(axis="x", length=0)
ax.set_xlim(-0.5, 1.68); ax.set_ylim(-6.3, 8.6)
ax.set_ylabel("position error (mm)")
ax.legend(loc="upper right", ncol=2, fontsize=6.6, handletextpad=0.1, columnspacing=0.6, borderaxespad=0.2)
fig.savefig(OUT, dpi=600)
print(len(app), np.mean([e for _, e in app]))
