"""Fig. 1: (a) the cell with the shared camera-profiler head (CAD); (b) the inspection chain and
where each hypothesis is tested. Solid: built and evaluated. Dashed: Stage-2 work."""
import sys, os, json, subprocess, tempfile, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch, Circle, Ellipse
from pstyle import *
apply()
OUT = sys.argv[1]
tmp = os.path.join(tempfile.gettempdir(), "rss_cell.npy")
subprocess.run([sys.executable, os.path.join(HERE, "render_cell.py"), tmp, "-62", "24"], check=True, capture_output=True)
img = np.load(tmp); P = json.load(open(tmp.replace(".npy", ".json")))
H, W = img.shape[:2]

fig = plt.figure(figsize=(FULL, 2.6))
# ---------------- (a) cell ----------------
ax = fig.add_axes([0.0, 0.0, 0.30, 0.90]); ax.imshow(img); ax.axis("off")
ax.set_xlim(-340, W + 340); ax.set_ylim(H + 30, -30)
# laser sheet and camera footprint (drawn over the render)
ax.add_patch(plt.Polygon([P["laser_exit"], P["laser_a"], P["laser_b"]], closed=True, fc=RED, alpha=0.13, ec="none"))
ax.plot([P["laser_a"][0], P["laser_b"][0]], [P["laser_a"][1], P["laser_b"][1]], color=RED, lw=1.3)
ax.add_patch(plt.Polygon([P["lens"], P["cam_a"], P["cam_b"]], closed=True, fc=BLUE, alpha=0.12, ec="none"))
def lab(key, text, tx, ty, ha="left"):
    x, y = P[key]
    ax.annotate(text, xy=(x, y), xytext=(tx, ty), ha=ha, va="center", fontsize=7, linespacing=0.95,
                arrowprops=dict(arrowstyle="-", color=LEADER, lw=0.5, shrinkA=1, shrinkB=0))
    ax.plot([x], [y], "o", ms=1.8, color=LEADER)
lab("scanner", "laser\nprofiler", W + 25, 120)
lab("head", "shared\nprinted head", W + 25, 640)
lab("laser_b", "laser line", W + 25, 1880)
lab("camera", "camera", -25, 640, "right")
lab("pad", "pad", -25, 1640, "right")
lab("belt", "belt", -25, 2150, "right")
tag(fig, 0.008, 0.94, "a", "Inspection cell")

# ---------------- (b) chain ----------------
bx = fig.add_axes([0.315, 0.0, 0.685, 0.90]); bx.set_xlim(0, 100); bx.set_ylim(0, 40); bx.axis("off")
ASP = (100 / (0.685 * FULL)) / (40 / (0.90 * 2.6))   # data units per inch, x over y: keeps badges round
tag(fig, 0.318, 0.94, "b", "Inspection chain and the three hypotheses")
w, h = 17.0, 7.2
xs = [0.5, 20.5, 40.5, 60.5]; rows = {0: 30.5, 1: 17.5, 2: 4.5}
def node(c, r, title, sub, done=True, x=None, ww=w, fill=None):
    x0 = xs[c] if x is None else x; y0 = rows[r]
    bx.add_patch(FancyBboxPatch((x0, y0), ww, h, boxstyle="round,pad=0,rounding_size=1.1",
                 fc=fill or (PALE if done else "white"), ec=NAVY if done else BLUE, lw=0.7,
                 ls="-" if done else (0, (3, 1.6))))
    bx.text(x0 + ww / 2, y0 + h * 0.68, title, ha="center", va="center", fontsize=7, weight="bold", color=NAVY)
    bx.text(x0 + ww / 2, y0 + h * 0.30, sub, ha="center", va="center", fontsize=6.4, color=INK, linespacing=0.95)
    return x0, y0
def arr(p, q, ls="-", col=NAVY, rad=0):
    bx.add_patch(FancyArrowPatch(p, q, arrowstyle="-|>", mutation_scale=6, lw=0.7, color=col, linestyle=ls,
                                 shrinkA=0, shrinkB=0, connectionstyle=f"arc3,rad={rad}"))
def badge(x, y, k):
    bx.add_patch(Ellipse((x, y), 3.8, 3.8 / ASP, fc=AMBER, ec="white", lw=0.6, zorder=5))
    bx.text(x, y, f"H{k}", ha="center", va="center", fontsize=6.3, color="white", weight="bold", zorder=6)
# row 0: appearance
node(0, 0, "Camera image", "overhead, 35 cm")
node(1, 0, "Detect", "YOLO11n box")
node(2, 0, "Segment", "body and contact\nface (U-Net)")
node(3, 0, "Appearance score", "PatchCore $s_a$")
for c in range(3): arr((xs[c] + w, rows[0] + h / 2), (xs[c + 1], rows[0] + h / 2))
# row 1: positioning -> laser
node(1, 1, "Locate on belt", "homography $H$,\nbelt scale $k$")
node(2, 1, "Look-then-move stop", "move short, photograph\nagain, correct")
node(3, 1, "Laser height map", "one profile per\n$\\Delta y = v/f$", done=False)
arr((xs[1] + w / 2, rows[0]), (xs[1] + w / 2, rows[1] + h))
arr((xs[1] + w, rows[1] + h / 2), (xs[2], rows[1] + h / 2))
arr((xs[2] + w, rows[1] + h / 2), (xs[3], rows[1] + h / 2), ls=(0, (3, 1.6)), col=BLUE)
badge((xs[2] + w + xs[3]) / 2, rows[1] + h + 2.4, 3)
# contact mask restricts the geometry analysis
arr((xs[2] + w * 0.8, rows[0]), (xs[2] + w * 0.8, rows[1] + h), col=GREY)
# row 2: geometry -> capacity
node(2, 2, "Register to CAD", "ICP residual $\\to$\ndamage geometry $g$", done=False)
node(3, 2, "Capacity model", "$\\hat F = f(g$, CAD,\nmaterial)", done=False)
arr((xs[3] + w / 2, rows[1]), (xs[2] + w * 0.75, rows[2] + h), ls=(0, (3, 1.6)), col=BLUE)
arr((xs[2] + w, rows[2] + h / 2), (xs[3], rows[2] + h / 2), ls=(0, (3, 1.6)), col=BLUE)
# ground truth
gx = 82.0
node(0, 1, "Robot-arm test", "measured load\ncapacity $F$", done=False, x=gx, ww=17.5, fill="#FBF3E6")
arr((xs[3] + w, rows[0] + h / 2), (gx + 8.75, rows[1] + h), col=AMBER, rad=-0.25)
arr((xs[3] + w, rows[2] + h / 2), (gx + 8.75, rows[1]), col=AMBER, rad=0.25)
badge(84.6, 30.0, 1); badge(84.6, 11.9, 2)
# legend
ly = 9.6
bx.add_patch(FancyBboxPatch((1, ly), 4.2, 2.6, boxstyle="round,pad=0,rounding_size=0.6", fc=PALE, ec=NAVY, lw=0.7))
bx.text(6.3, ly + 1.3, "built and evaluated", fontsize=6.6, va="center")
bx.add_patch(FancyBboxPatch((1, ly - 4.6), 4.2, 2.6, boxstyle="round,pad=0,rounding_size=0.6", fc="white", ec=BLUE, lw=0.7, ls=(0, (3, 1.6))))
bx.text(6.3, ly - 3.3, "Stage-2 work", fontsize=6.6, va="center")
bx.add_patch(Ellipse((3.1, ly - 7.9), 3.0, 3.0 / ASP, fc=AMBER, ec="none")); bx.text(6.3, ly - 7.9, "hypothesis tested", fontsize=6.6, va="center")
fig.savefig(OUT)
