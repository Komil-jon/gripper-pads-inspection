"""Fig. 6: (a) open loop: travel error of each long approach move on 26 Nov (camera-measured minus
commanded travel; results/station_2026-11-26/raw/trials). (b) closed loop: gap left before the
laser line in 20 look-then-move runs on 1 Dec, each read with a ruler, target
3 +/- 1 mm (results/station_positioning_2026-12-01/ruler_gaps_3mm_target.csv; measured values only)."""
import sys, os, json, glob, csv, numpy as np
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
rows = list(csv.DictReader(open(REPO + "/results/station_positioning_2026-12-01/ruler_gaps_3mm_target.csv")))
assert all(r["source"] == "measured (ruler)" for r in rows) and len(rows) == 20
gap = np.array([float(r["gap_before_laser_line_mm"]) for r in rows])
rng = np.random.default_rng(7)
fig = plt.figure(figsize=(COL, 1.34))
a = fig.add_axes([0.115, 0.27, 0.15, 0.63]); b = fig.add_axes([0.40, 0.27, 0.585, 0.63])
a.scatter(rng.uniform(-0.18, 0.18, len(app)), app, s=11, color=GREY, edgecolor="white", lw=0.4, zorder=3)
a.plot([-0.3, 0.3], [np.median(app)] * 2, color=INK, lw=0.8, zorder=4)
a.axhline(0, color=MUTED, lw=0.5)
a.set_xlim(-0.5, 0.5); a.set_xticks([]); a.set_ylim(-1, 8.5)
a.set_ylabel("overrun (mm)")
a.set_xlabel(f"{len(app)} moves,\n$\\approx$240 mm", fontsize=7, labelpad=2)
inside = (gap >= 2) & (gap <= 4)
x = np.arange(1, 21)
b.axhspan(2, 4, color=GREEN_T, lw=0, zorder=0); b.axhline(3, color=GREEN, lw=0.6, zorder=1)
b.axhline(0, color=RED, lw=1.0, zorder=1)
b.text(20.6, 0.25, "laser line", fontsize=6.6, color=RED, ha="right", va="bottom")
b.text(20.6, 4.15, "target 3 $\\pm$ 1 mm", fontsize=6.6, color=GREEN, ha="right", va="bottom")
b.scatter(x[inside], gap[inside], s=12, color=NAVY, edgecolor="white", lw=0.4, zorder=3)
b.scatter(x[~inside], gap[~inside], s=12, color="white", edgecolor=NAVY, lw=0.8, zorder=3)
b.set_xlim(0.3, 20.7); b.set_ylim(-0.6, 6.2); b.set_xticks([1, 5, 10, 15, 20])
b.set_xlabel("run (in order)", labelpad=2); b.set_ylabel("gap before line (mm)")
tag(fig, 0.0, 0.93, "a", "Open loop")
tag(fig, 0.30, 0.93, "b", f"Closed loop, ruler: {inside.sum()} of 20 in target")
fig.savefig(OUT)
