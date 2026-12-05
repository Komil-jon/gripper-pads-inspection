"""Figure 4: inspection sequence with the shared camera and scanner head, horizontal axis to scale.
s = leading-edge position along the belt in mm, laser line at s = 0.
Camera centre 184 mm upstream of the laser line (hardware/inspection_head_v2), 350 mm above the belt,
drawn with the C920's wide (about 70 deg) axis along the belt, so its view covers the laser line.
Planned positioning: photo 1 detects the pad; the belt centres it under the camera, where photo 2
re-measures the leading edge without parallax and near the lens centre; a move with gentle ramps
(4 mm/s^2, to keep traction and avoid slip) takes it to the stop line 3 mm before the laser; one
constant-speed scan move (5 mm/s) then carries it through the laser. Detection position (-270 mm)
is a test value. Pad length 40 mm."""
import sys, os, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Polygon, FancyArrowPatch, ConnectionPatch
from figstyle import apply, INK, MUTED, LEADER, NAVY, BLUE, RED, CM, panel_title
apply()
OUT = sys.argv[1]
PAD = "#E39A4A"
C, H, L, v, vp, a, m = 184.0, 350.0, 40.0, 5.0, 10.0, 10.0, 3.0
AG = 4.0                                                   # gentle positioning ramps (mm/s^2)
VIEW = H * np.tan(np.radians(70.4 / 2))
DET, STOP = -270.0, -m
NAD = -C + L / 2                                           # leading edge when the pad is centred under the camera
X0, X1 = -340.0, 80.0

fig = plt.figure(figsize=(16 * CM, 15.6 * CM))
AX = [0.11, 0.555, 0.86, 0.395]
ax = fig.add_axes(AX); ax.set_xlim(X0, X1); ax.set_ylim(-40, 96); ax.axis("off")
ax.add_patch(Rectangle((X0, -6), X1 - X0 - 2, 6, fc="#3C4045", ec="none"))                         # belt
ax.add_patch(FancyArrowPatch((22, 52), (72, 52), arrowstyle="-|>", mutation_scale=12, color=NAVY, lw=1.6))
ax.text(47, 55, "belt travel", ha="center", va="bottom", fontsize=10, color=INK)
ax.add_patch(Polygon([[-C - 7, 88], [-C + 7, 88], [-C, 80]], fc=NAVY))
ax.add_patch(Polygon([[-C, 80], [-C - VIEW, 0], [-C + VIEW, 0]], fc=BLUE, alpha=0.09, ec=BLUE, ls=(0, (3, 2)), lw=0.8))
ax.text(-C, 90, "camera", ha="center", va="bottom", fontsize=10)
ax.add_patch(Rectangle((-10, 81), 20, 8, fc=NAVY)); ax.text(0, 90, "laser profiler", ha="center", va="bottom", fontsize=10)
ax.add_patch(Polygon([[0, 81], [-4, 7], [4, 7]], fc=RED, alpha=0.16, ec="none"))
ax.plot([0, 0], [81, -10], color=RED, lw=1.2)
ax.add_patch(FancyArrowPatch((-C, 70), (0, 70), arrowstyle="<|-|>", mutation_scale=7, color=MUTED, lw=0.9, shrinkA=0, shrinkB=0))
ax.text(-C / 2, 72.5, f"{C:.0f} mm", ha="center", va="bottom", fontsize=10)
ax.add_patch(Rectangle((DET - L, 0), L, 7, fc=PAD, ec=INK, lw=0.6))
ax.add_patch(Rectangle((NAD - L, 0), L, 7, fc=PAD, ec=INK, lw=0.6))
ax.plot([-C, -C], [7, 80], color=BLUE, lw=0.7, ls=(0, (2, 2)))
ax.add_patch(Rectangle((STOP - L, 0), L, 7, fc=PAD, ec=INK, lw=0.6))
ax.plot([STOP, STOP], [-10, 40], color=INK, lw=0.9, ls=(0, (6, 2, 1, 2)))
ax.text(STOP - 3, 41, "stop line", ha="right", va="bottom", fontsize=10, bbox=dict(fc="white", ec="none", pad=0.5, alpha=0.8))
ax.text(DET - L / 2, -14, "1. detect pad and\nits leading edge", ha="center", va="top", fontsize=10)
ax.text(-C, -14, "2. re-measure directly\nunder the camera", ha="center", va="top", fontsize=10)
ax.text(-4, -14, "3. move to the\nstop line", ha="right", va="top", fontsize=10)
ax.text(8, -14, "4. constant-\nspeed scan", ha="left", va="top", fontsize=10)
# magnified detail of the 3 mm gap
D0, D1, DY0, DY1 = -9.0, 5.0, -4.0, 12.0
ax.add_patch(Rectangle((D0, DY0), D1 - D0, DY1 - DY0, fill=False, ec=INK, lw=0.7))
dx = fig.add_axes([0.47, 0.725, 0.20, 0.11]); dx.set_xlim(D0, D1); dx.set_ylim(DY0, DY1)
dx.set_xticks([]); dx.set_yticks([])
for sp in dx.spines.values(): sp.set_color(INK); sp.set_linewidth(0.7)
dx.add_patch(Rectangle((D0, -6), D1 - D0, 6, fc="#3C4045", ec="none"))
dx.add_patch(Rectangle((STOP - L, 0), L, 7, fc=PAD, ec=INK, lw=0.6))
dx.axvline(STOP, color=INK, lw=0.9, ls=(0, (6, 2, 1, 2))); dx.axvline(0, color=RED, lw=1.2)
dx.add_patch(FancyArrowPatch((STOP, 9.5), (0, 9.5), arrowstyle="<|-|>", mutation_scale=6, color=INK, lw=0.8, shrinkA=0, shrinkB=0))
dx.text(1.0, 9.5, "3 mm", ha="left", va="center", fontsize=10)
for (xa, ya), (xb, yb) in [((D0, DY1), (1, 1)), ((D0, DY0), (1, 0))]:
    fig.add_artist(ConnectionPatch((xa, ya), (xb, yb), coordsA="data", axesA=ax, coordsB="axes fraction", axesB=dx, color=LEADER, lw=0.6))
scale = (dx.get_position().width / (D1 - D0)) / (AX[2] / (X1 - X0))
dx.text(0.5, -0.06, f"detail, ×{scale:.0f}", transform=dx.transAxes, ha="center", va="top", fontsize=10)
panel_title(fig, 0.01, 0.968, "(a)", "Station geometry, horizontal axis to scale")

# (b) commanded speed against leading-edge position
bx = fig.add_axes([0.11, 0.075, 0.86, 0.39])
def trap(s0, s1, vmax, acc, n=800):
    s = np.linspace(s0, s1, n); d = np.minimum(s - s0, s1 - s)
    return s, np.minimum(vmax, np.sqrt(np.maximum(2 * acc * d, 0)))
s1, sp1 = trap(DET, NAD, vp, AG)                                                 # bring the pad under the camera
s1b, sp1b = trap(NAD, STOP, vp, AG)                                               # move to the stop line
END = L + m + v * v / (2 * a)
s2 = np.linspace(STOP, END, 1200)                                                 # one constant-speed scan move
sp2 = np.minimum.reduce([np.full_like(s2, v), np.sqrt(np.maximum(2 * a * (s2 - STOP), 0)), np.sqrt(np.maximum(2 * a * (END - s2), 0))])
bx.grid(axis="y", color="#E3E7EB", lw=0.7); bx.set_axisbelow(True)
bx.axvspan(-C - VIEW, -C + VIEW, color=BLUE, alpha=0.06, lw=0)
for s_, sp in [(s1, sp1), (s1b, sp1b), (s2, sp2)]:
    bx.fill_between(s_, sp, color=NAVY, alpha=0.07, lw=0); bx.plot(s_, sp, color=NAVY, lw=1.6)
bx.axvspan(-m, L + m, color=RED, alpha=0.09, lw=0)
for xg, col, ls in [(DET, MUTED, (0, (2, 2))), (NAD, BLUE, (0, (2, 2))), (STOP, INK, (0, (6, 2, 1, 2))), (0, RED, (0, (2, 2)))]:
    bx.axvline(xg, color=col, lw=0.8, ls=ls)
bx.text(DET - 2, 11.3, "photo 1", ha="right", va="center", fontsize=10)
bx.text(NAD + 2, 11.3, "photo 2", ha="left", va="center", fontsize=10)
bx.text(STOP - 1.5, 11.3, "stop line", ha="right", va="center", fontsize=10)
bx.text(3, 11.3, "profiles recorded", ha="left", va="center", fontsize=10)
bx.text(-C - 47, 11.3, "camera view", ha="center", va="center", fontsize=10)
bx.text((DET + NAD) / 2, 8.3, "centre under\ncamera", ha="center", va="center", fontsize=10)
bx.text((NAD + STOP) / 2, 8.3, f"move to stop line, {vp:.0f} mm/s", ha="center", va="center", fontsize=10)
bx.text(L / 2 + 9, 3.6, f"scan, {v:.0f} mm/s", ha="center", va="center", fontsize=10)
bx.annotate("gentle ramps keep\ntraction, limiting slip", xy=(STOP - 6, 6.5), xytext=(-62, 3.2), ha="center", va="center", fontsize=10, color=INK,
            arrowprops=dict(arrowstyle="-", color=LEADER, lw=0.7, shrinkA=2, shrinkB=0))
bx.set_xlim(X0, X1); bx.set_ylim(0, 12); bx.set_yticks([0, 2, 4, 6, 8, 10])
bx.set_xlabel("Leading-edge position relative to the laser line, s (mm)"); bx.set_ylabel("Belt speed (mm/s)")
bx.spines[["top", "right"]].set_visible(False)
panel_title(fig, 0.01, 0.495, "(b)", "Commanded belt speed, with the firmware's trapezoidal ramps")
fig.savefig(OUT, dpi=300)
