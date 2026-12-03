"""Fig. 4: (a) the conveyor hardware, labelled (schematic side view, not to scale): belt over two
rollers, stepper motor on one roller through a TB6600 driver and an Arduino Uno that the laptop
commands over USB with bounded, acknowledged moves; printed frame and the shared head carrying the
camera and the laser profiler (hardware/inspection_head_v2). (b) Positioning sequence, belt axis to
scale: s = leading-edge position, laser line at s = 0, camera axis 184 mm upstream, pad 40 mm,
target 3 mm before the line (results/station_positioning_2026-12-01). Same sequence as the
preliminary report."""
import sys, numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Polygon, FancyArrowPatch, Circle, FancyBboxPatch
from pstyle import *
apply()
OUT = sys.argv[1]
PADF = "#E8EEF4"; BELTC = "#3C4045"; FRAMEC = "#C9CED3"; HEADC = BLUE
FH = 2.70
fig = plt.figure(figsize=(COL, FH))

# ---------------- (a) hardware ----------------
ha = 1.30 / FH
ax = fig.add_axes([0.0, 1.23 / FH, 1.0, ha]); ax.set_xlim(-372, 118); ax.set_ylim(-92, 92); ax.axis("off")
def arrow(a, p, q, col=INK, lw=0.7, st="-|>", ms=6, ls="-"):
    a.add_patch(FancyArrowPatch(p, q, arrowstyle=st, mutation_scale=ms, lw=lw, color=col, shrinkA=0, shrinkB=0, linestyle=ls))
def label(a, xy, txt, at, ha_="left", col=INK, fs=6.4):
    a.annotate(txt, xy, at, fontsize=fs, ha=ha_, va="center", color=col, linespacing=0.92,
               arrowprops=dict(arrowstyle="-", color=LEADER, lw=0.45, shrinkA=1.5, shrinkB=0))
    a.plot(*xy, "o", ms=1.4, color=LEADER, zorder=6)
# printed frame (one column of the two-column gantry, behind the belt) and its top profile
ax.add_patch(Rectangle((-118, -46), 18, 118, fc=FRAMEC, ec="none", zorder=0))
ax.add_patch(Rectangle((-236, 66), 262, 6, fc=FRAMEC, ec="none", zorder=0))
# belt loop and rollers
R = 11; xl, xr = -322, 48
ax.add_patch(Rectangle((xl, -4), xr - xl, 4, fc=BELTC, ec="none", zorder=2))
ax.add_patch(Rectangle((xl, -2 * R - 0.5), xr - xl, 3, fc=BELTC, ec="none", zorder=2))
for x in (xl, xr):
    ax.add_patch(Circle((x, -R), R, fc="white", ec=BELTC, lw=1.6, zorder=2)); ax.plot(x, -R, "o", ms=1.5, color=BELTC, zorder=3)
# stepper motor on the drive roller
ax.add_patch(Rectangle((xr + 16, -R - 12), 24, 24, fc=NAVY, ec="none", zorder=3))
ax.plot([xr, xr + 16], [-R, -R], color=NAVY, lw=1.6, zorder=2)
# head with camera and profiler
ax.add_patch(Rectangle((-196, 58), 214, 8, fc=HEADC, ec="none", zorder=3))
ax.add_patch(Rectangle((-194, 48), 20, 10, fc=INK, ec="none", zorder=3))
ax.add_patch(Rectangle((-14, 66), 30, 18, fc="#5B6570", ec="none", zorder=3))
ax.plot([0, 0], [58, 0], color=RED, lw=1.0, zorder=1)
ax.add_patch(Polygon([[0, 58], [-6, 1], [6, 1]], fc=RED, alpha=0.13, ec="none", zorder=1))
ax.add_patch(Polygon([[-184, 48], [-240, 1], [-128, 1]], fc=BLUE, alpha=0.07, ec="none", zorder=1))
ax.add_patch(Rectangle((-80, 0), 40, 7, fc=PADF, ec=NAVY, lw=0.6, zorder=3))
arrow(ax, (-300, 14), (-262, 14), INK, 0.8); ax.text(-300, 18, "belt travel", fontsize=6.4, va="bottom")
# electronics
def blk(x, y, w, h, title, sub):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=4", fc=PALE, ec=NAVY, lw=0.6, zorder=3))
    ax.text(x + w / 2, y + h * 0.66, title, ha="center", va="center", fontsize=6.6, weight="bold", color=NAVY, zorder=4)
    ax.text(x + w / 2, y + h * 0.27, sub, ha="center", va="center", fontsize=6.0, color=INK, zorder=4)
by, bh = -88, 34
blk(-366, by, 96, bh, "laptop", "vision, planning")
blk(-232, by, 96, bh, "Arduino Uno", "bounded moves")
blk(-98, by, 84, bh, "TB6600", "stepper driver")
arrow(ax, (-270, by + bh / 2), (-232, by + bh / 2), NAVY, 0.7); ax.text(-251, by + bh / 2 + 3, "USB", ha="center", va="bottom", fontsize=5.8, color=NAVY)
arrow(ax, (-136, by + bh / 2), (-98, by + bh / 2), NAVY, 0.7); ax.text(-117, by + bh / 2 + 3, "step/dir", ha="center", va="bottom", fontsize=5.8, color=NAVY)
ax.add_patch(FancyArrowPatch((-14, by + bh / 2), (xr + 28, -R - 12), connectionstyle="angle,angleA=0,angleB=90,rad=0",
                             arrowstyle="-|>", mutation_scale=6, lw=0.7, color=NAVY, shrinkA=0, shrinkB=0))
# labels
label(ax, (-184, 53), "camera", (-268, 62), "right")
label(ax, (-60, 62), "shared printed head", (-60, 84), "center")
label(ax, (16, 76), "laser profiler", (36, 84), "left")
label(ax, (0, 30), "laser line", (-12, 40), "right")
label(ax, (-109, 40), "printed\nframe", (-150, 34), "right")
label(ax, (-60, 7), "pad", (-60, 26), "center")
label(ax, (xr + 28, 1), "stepper\nmotor", (xr + 30, 30), "center")
label(ax, (xl - 9, -18), "rollers", (-352, -38), "center")
ax.plot([xr - 8, -330 + 0], [-30, -38], alpha=0)  # spacer
label(ax, (-250, -2), "belt", (-262, -40), "center")
tag(fig, 0.0, 2.58 / FH, "a", "Conveyor hardware (schematic)")

# ---------------- (b) positioning sequence ----------------
C, L, GAP = 184.0, 40.0, 3.0
HALF = 350 * np.tan(np.radians(70.4 / 2))
DET, NAD, TGT = -270.0, -C + L / 2, -GAP
YC = 62
hb = 1.06 / FH
bx = fig.add_axes([0.0, 0.0, 1.0, hb]); bx.set_xlim(-352, 66); bx.set_ylim(-25, 79); bx.axis("off")
bx.add_patch(Rectangle((-350, -5), 412, 5, fc=BELTC, ec="none"))
bx.add_patch(Polygon([[-C, YC], [-C - HALF, 0], [-C + HALF, 0]], fc=BLUE, alpha=0.08, ec="none"))
bx.add_patch(Rectangle((-C - 9, YC), 18, 7, fc=INK)); bx.text(-C, YC + 8.5, "camera", ha="center", va="bottom", fontsize=6.6)
bx.plot([-C, -C], [7, YC], color=BLUE, lw=0.6, ls=(0, (2, 2)))
bx.add_patch(Rectangle((-10, YC), 20, 7, fc="#5B6570")); bx.text(0, YC + 8.5, "laser profiler", ha="center", va="bottom", fontsize=6.6)
bx.add_patch(Polygon([[0, YC], [-5, 6], [5, 6]], fc=RED, alpha=0.15, ec="none")); bx.plot([0, 0], [YC, -8], color=RED, lw=1.0)
arrow(bx, (-C, YC - 8), (0, YC - 8), MUTED, 0.6, "<|-|>", 5)
bx.text(-C / 2, YC - 6.5, "184 mm", ha="center", va="bottom", fontsize=6.6)
for s, ls, a in [(DET, (0, (2, 1.2)), 0.6), (NAD, "-", 1.0), (TGT, "-", 1.0)]:
    bx.add_patch(Rectangle((s - L, 0), L, 7, fc=PADF, ec=NAVY, lw=0.6, ls=ls, alpha=a))
bx.plot([TGT, TGT], [-8, 30], color=GREEN, lw=0.7, ls=(0, (4, 1.5, 1, 1.5)))
bx.text(TGT - 2, 31, "target, 3 mm\nbefore the line", ha="right", va="bottom", fontsize=6.2, color=GREEN, linespacing=0.95)
arrow(bx, (DET + 2, 13), (NAD - 2, 13), NAVY, 0.8)
arrow(bx, (NAD + 2, 13), (TGT - 2, 13), NAVY, 0.8)
bx.text((NAD + TGT) / 2 - 8, 15, "final move, gentle ramps", ha="center", va="bottom", fontsize=6.2, color=NAVY)
bx.text((DET + NAD) / 2, 15, "centre", ha="center", va="bottom", fontsize=6.2, color=NAVY)
for s, t, ha_ in [(DET - L / 2, "1  photo 1:\npad detected", "center"), (NAD - L / 2, "2  photo 2: pad\ncentred under the lens", "center"),
                  (TGT - 4, "3  stop", "right"), (6, "4  scan", "left")]:
    bx.text(s, -9, t, ha=ha_, va="top", fontsize=6.4, linespacing=0.95)
tag(fig, 0.0, 1.10 / FH, "b", "Positioning sequence (belt axis to scale)")
fig.savefig(OUT)
