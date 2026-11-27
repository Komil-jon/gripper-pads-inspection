"""Figure 4: inspection sequence, horizontal axis to scale.
s = position along the belt in mm, laser line at s = 0. Station settings:
camera-to-laser offset 100 mm, scan speed 5 mm/s, positioning speed 10 mm/s,
acceleration 10 mm/s^2, edge margin 2 mm; representative pad length 40 mm."""
import sys, os, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Polygon, FancyArrowPatch
from figstyle import apply, INK, MUTED, LEADER, NAVY, BLUE, RED, CM, panel_title
apply()
OUT = sys.argv[1]
PAD = "#E39A4A"
D, L, v, vp, a, m = 100.0, 40.0, 5.0, 10.0, 10.0, 2.0
run = v * v / (2 * a); stop = -(m + run)
X0, X1 = -150.0, 62.0

fig = plt.figure(figsize=(16 * CM, 15.6 * CM))
ax = fig.add_axes([0.11, 0.555, 0.86, 0.395]); ax.set_xlim(X0, X1); ax.set_ylim(-36, 96); ax.axis("off")
def dim(x0, x1, y, text, ty=None, ha="center", tx=None):
    ax.add_patch(FancyArrowPatch((x0, y), (x1, y), arrowstyle="<|-|>", mutation_scale=7, color=MUTED, lw=0.9, shrinkA=0, shrinkB=0))
    ax.text((x0 + x1) / 2 if tx is None else tx, y + 2.5 if ty is None else ty, text, ha=ha, va="bottom", fontsize=10, color=INK)
# belt
ax.add_patch(Rectangle((X0 + 2, -6), X1 - X0 - 4, 6, fc="#3C4045", ec="none"))
# direction of travel
ax.add_patch(FancyArrowPatch((14, 50), (56, 50), arrowstyle="-|>", mutation_scale=12, color=NAVY, lw=1.6))
ax.text(35, 53, "belt travel", ha="center", va="bottom", fontsize=10, color=NAVY)
# camera and field of view
ax.add_patch(Polygon([[-D - 6, 88], [-D + 6, 88], [-D, 80]], fc=NAVY))
ax.add_patch(Polygon([[-D, 80], [-D - 42, 0], [-D + 42, 0]], fc=BLUE, alpha=0.09, ec=BLUE, ls=(0, (3, 2)), lw=0.8))
ax.text(-D, 90, "camera", ha="center", va="bottom", fontsize=10)
ax.add_patch(Rectangle((-D - L / 2, 0), L, 7, fc=PAD, ec=INK, lw=0.6))
# laser
ax.add_patch(Rectangle((-9, 81), 18, 8, fc=NAVY)); ax.text(0, 90, "laser profiler", ha="center", va="bottom", fontsize=10)
ax.add_patch(Polygon([[0, 81], [-4, 7], [4, 7]], fc=RED, alpha=0.16, ec="none"))
ax.plot([0, 0], [81, -10], color=RED, lw=1.2)
# pad waiting at the stop line, with the profiles it will receive
ax.plot([stop, stop], [-10, 40], color=INK, lw=0.9, ls=(0, (6, 2, 1, 2)))
ax.text(stop - 1.5, 41, "stop line", ha="right", va="bottom", fontsize=10)
ax.add_patch(Rectangle((stop - L, 0), L, 7, fc=PAD, ec=INK, lw=0.6))
for s in np.arange(stop - L + 1.5, stop, 2.5): ax.plot([s, s], [7, 11], color=RED, lw=0.7)
# dimensions
dim(-D, 0, 70, f"offset D = {D:.0f} mm (calibrated)")
dim(stop, 0, 20, f"{-stop:.2f} mm: run-in v²/2a\n+ 2 mm margin", ty=16.5, ha="left", tx=4)
# step captions under the belt
ax.text(-D, -14, "1  detect pad and\nits leading edge", ha="center", va="top", fontsize=10)
ax.text(stop - L / 2, -14, "2  hold at stop line,\ncamera re-checks", ha="center", va="top", fontsize=10)
ax.text(33, -14, "3  scan: one profile\nevery Δy = v/f", ha="center", va="top", fontsize=10, color=RED)
panel_title(fig, 0.01, 0.968, "(a)", "Station geometry, horizontal axis to scale")

# (b) commanded speed against leading-edge position
bx = fig.add_axes([0.11, 0.075, 0.86, 0.39])
def trap(s0, s1, vmax, acc, n=600):
    s = np.linspace(s0, s1, n); d = np.minimum(s - s0, s1 - s)
    return s, np.minimum(vmax, np.sqrt(np.maximum(2 * acc * d, 0)))
bx.grid(axis="y", color="#E3E7EB", lw=0.7); bx.set_axisbelow(True)
for s0, s1, vm in [(-D, stop, vp), (stop, L + m + run, v)]:
    s_, sp = trap(s0, s1, vm, a)
    bx.fill_between(s_, sp, color=NAVY, alpha=0.07, lw=0)
    bx.plot(s_, sp, color=NAVY, lw=1.6)
bx.axvspan(-m, L + m, color=RED, alpha=0.09, lw=0)
for xg, lab, col, ls in [(-D, "camera", MUTED, (0, (2, 2))), (stop, "stop line", INK, (0, (6, 2, 1, 2))), (0, "laser line", RED, (0, (2, 2)))]:
    bx.axvline(xg, color=col, lw=0.8, ls=ls)
bx.text(-D + 1.5, 11.3, "camera", ha="left", va="center", color=MUTED, fontsize=10)
bx.text(stop - 1.5, 11.3, "stop line", ha="right", va="center", color=INK, fontsize=10)
bx.text(L / 2 + 3, 11.3, "profiles recorded", ha="center", va="center", color=RED, fontsize=10)
bx.text((-D + stop) / 2, 8.6, f"fast approach, {vp:.0f} mm/s", ha="center", va="center", color=INK, fontsize=10)
bx.text(L / 2, 3.6, f"scan, {v:.0f} mm/s", ha="center", va="center", color=INK, fontsize=10)
bx.annotate("hold", xy=(stop, 0.2), xytext=(stop - 14, 2.6), ha="center", fontsize=10, color=MUTED,
            arrowprops=dict(arrowstyle="-", color=LEADER, lw=0.7, shrinkA=2, shrinkB=0))
bx.set_xlim(X0, X1); bx.set_ylim(0, 12); bx.set_yticks([0, 2, 4, 6, 8, 10])
bx.set_xlabel("Leading-edge position relative to the laser line, s (mm)"); bx.set_ylabel("Belt speed (mm/s)")
bx.spines[["top", "right"]].set_visible(False)
panel_title(fig, 0.01, 0.495, "(b)", "Commanded belt speed, with the firmware's trapezoidal ramps")
fig.savefig(OUT, dpi=300)
