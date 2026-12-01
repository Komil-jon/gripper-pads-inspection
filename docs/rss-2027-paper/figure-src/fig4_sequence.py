"""Positioning on the shared head, side view; belt axis to scale, heights not.
s = position of the pad's leading edge along the belt, laser line at s = 0. Camera axis 184 mm
upstream of the laser line (hardware/inspection_head_v2), 350 mm above the belt; the view drawn
uses the C920's wide (about 70 deg) axis along the belt. Photo 1 finds the pad (example position
-270 mm); the belt centres it under the camera, where photo 2 re-measures the leading edge without
parallax; a hand-over move with gentle ramps brings it to the target 2 mm before the laser line;
one constant-speed move scans it. Pad length 40 mm. Same sequence as the preliminary report."""
import sys, numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Polygon, FancyArrowPatch
from pstyle import *
apply()
OUT = sys.argv[1]
C, L, GAP = 184.0, 40.0, 2.0
HALF = 350 * np.tan(np.radians(70.4 / 2))
DET, NAD, TGT = -270.0, -C + L / 2, -GAP
PADF = "#E8EEF4"; BELTC = "#3C4045"
YC = 62                                                     # drawn camera height (not to scale)

fig = plt.figure(figsize=(COL, 1.34))
ax = fig.add_axes([0.0, 0.0, 1.0, 1.0]); ax.set_xlim(-352, 66); ax.set_ylim(-25, 79); ax.axis("off")
def arrow(p, q, col=INK, lw=0.7, st="-|>", ms=6, ls="-"):
    ax.add_patch(FancyArrowPatch(p, q, arrowstyle=st, mutation_scale=ms, lw=lw, color=col, shrinkA=0, shrinkB=0, linestyle=ls))
ax.add_patch(Rectangle((-350, -5), 412, 5, fc=BELTC, ec="none"))
# camera and its view
ax.add_patch(Polygon([[-C, YC], [-C - HALF, 0], [-C + HALF, 0]], fc=BLUE, alpha=0.08, ec="none"))
ax.add_patch(Rectangle((-C - 9, YC), 18, 7, fc=NAVY)); ax.text(-C, YC + 8.5, "camera", ha="center", va="bottom", fontsize=7)
ax.plot([-C, -C], [7, YC], color=BLUE, lw=0.6, ls=(0, (2, 2)))
# laser
ax.add_patch(Rectangle((-10, YC), 20, 7, fc=NAVY)); ax.text(0, YC + 8.5, "laser profiler", ha="center", va="bottom", fontsize=7)
ax.add_patch(Polygon([[0, YC], [-5, 6], [5, 6]], fc=RED, alpha=0.15, ec="none")); ax.plot([0, 0], [YC, -8], color=RED, lw=1.0)
arrow((-C, YC - 8), (0, YC - 8), MUTED, 0.6, "<|-|>", 5)
ax.text(-C / 2, YC - 6.5, "184 mm", ha="center", va="bottom", fontsize=7)
# pads: detected, centred under the camera, at the target
for s, ls, a in [(DET, (0, (2, 1.2)), 0.6), (NAD, "-", 1.0), (TGT, "-", 1.0)]:
    ax.add_patch(Rectangle((s - L, 0), L, 7, fc=PADF, ec=NAVY, lw=0.6, ls=ls, alpha=a))
ax.plot([TGT, TGT], [-8, 30], color=GREEN, lw=0.7, ls=(0, (4, 1.5, 1, 1.5)))
ax.text(TGT - 2, 31, "target, 2 mm\nbefore the line", ha="right", va="bottom", fontsize=6.4, color=GREEN, linespacing=0.95)
# moves
arrow((DET + 2, 13), (NAD - 2, 13), NAVY, 0.8)
arrow((NAD + 2, 13), (TGT - 2, 13), NAVY, 0.8)
ax.text((NAD + TGT) / 2 - 8, 15, "hand-over, gentle ramps", ha="center", va="bottom", fontsize=6.4, color=NAVY)
ax.text((DET + NAD) / 2, 15, "centre", ha="center", va="bottom", fontsize=6.4, color=NAVY)
arrow((-346, 30), (-306, 30), INK, 0.8); ax.text(-346, 33, "belt travel", ha="left", va="bottom", fontsize=6.4)
# step labels under the belt
for s, t, ha in [(DET - L / 2, "1  photo 1:\npad detected", "center"), (NAD - L / 2, "2  photo 2: pad\ncentred under the lens", "center"),
                 (TGT - 4, "3  stop", "right"), (6, "4  scan", "left")]:
    ax.text(s, -9, t, ha=ha, va="top", fontsize=6.6, linespacing=0.95)
fig.savefig(OUT)
