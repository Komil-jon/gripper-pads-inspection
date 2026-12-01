"""Fig. 1: (a) the cell with the shared camera-profiler head (CAD); (b) the built conveyor seen by the
overhead camera of the preliminary trials (26 Nov session, photo 01, PLA pad); (c) the inspection chain
and where each hypothesis is tested. Solid: built and evaluated. Dashed: Stage-2 work."""
import sys, os, json, subprocess, tempfile, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch, Circle, Ellipse
from pstyle import *
from PIL import Image, ImageOps
REPO = os.path.abspath(os.path.join(HERE, "../../.."))
apply()
OUT = sys.argv[1]
tmp = os.path.join(tempfile.gettempdir(), "rss_cell.npy")
subprocess.run([sys.executable, os.path.join(HERE, "render_cell.py"), tmp, "-62", "24"], check=True, capture_output=True)
img = np.load(tmp); P = json.load(open(tmp.replace(".npy", ".json")))
H, W = img.shape[:2]

FH = 2.42
fig = plt.figure(figsize=(FULL, FH))
# ---------------- (a) cell ----------------
ax = fig.add_axes([0.0, 0.0, 0.27, 0.90]); ax.imshow(img); ax.axis("off")
ax.set_xlim(-400, W + 470); ax.set_ylim(H + 30, -30)
ax.add_patch(plt.Polygon([P["laser_exit"], P["laser_a"], P["laser_b"]], closed=True, fc=RED, alpha=0.13, ec="none"))
ax.plot([P["laser_a"][0], P["laser_b"][0]], [P["laser_a"][1], P["laser_b"][1]], color=RED, lw=1.3)
ax.add_patch(plt.Polygon([P["lens"], P["cam_a"], P["cam_b"]], closed=True, fc=BLUE, alpha=0.12, ec="none"))
def lab(key, text, tx, ty, ha="left"):
    x, y = P[key]
    ax.annotate(text, xy=(x, y), xytext=(tx, ty), ha=ha, va="center", fontsize=7, linespacing=0.95,
                arrowprops=dict(arrowstyle="-", color=LEADER, lw=0.5, shrinkA=1, shrinkB=0))
    ax.plot([x], [y], "o", ms=1.8, color=LEADER)
lab("scanner", "laser\nprofiler", W + 25, 120)
lab("head", "shared\nhead", W + 25, 640)
lab("laser_b", "laser\nline", W + 25, 1880)
lab("camera", "camera", -25, 640, "right")
lab("pad", "pad", -25, 1640, "right")
lab("belt", "belt", -25, 2150, "right")
tag(fig, 0.004, 0.94, "a", "Cell with the shared head (CAD)")

# ---------------- (b) the built conveyor, from the overhead camera ----------------
ph = ImageOps.exif_transpose(Image.open(REPO + "/data/field_tests/2026-11-26_cv_raw/01_20261126_165256.jpg")).convert("RGB")
ph = ph.crop((560, 0, 2500, 3800))
pw = 0.90 * FH * ph.width / ph.height / FULL
px = fig.add_axes([0.278, 0.0, pw, 0.90]); px.imshow(ph); frame_image(px)
def plab(x, y, t, col=NAVY):
    px.text(x, y, t, fontsize=6.4, color="white", ha="center", va="center", linespacing=0.95,
            bbox=dict(boxstyle="round,pad=0.18", fc=col, ec="none", alpha=0.88))
plab(970, 3550, "belt"); plab(1250, 1050, "pad"); plab(240, 3050, "printed\nframe")
px.add_patch(FancyArrowPatch((970, 1750), (970, 2650), arrowstyle="-|>", mutation_scale=8, lw=1.1, color="white"))
px.text(1060, 2200, "travel", rotation=-90, fontsize=6.4, color="white", ha="left", va="center")
tag(fig, 0.278, 0.94, "b", "Built cell")

# ---------------- (c) chain ----------------
X0 = 0.278 + pw + 0.012
bx = fig.add_axes([X0, 0.0, 1 - X0, 0.90]); bx.set_xlim(0, 100); bx.set_ylim(0, 40); bx.axis("off")
ASP = (100 / ((1 - X0) * FULL)) / (40 / (0.90 * FH))   # data units per inch, x over y: keeps badges round
tag(fig, X0 + 0.003, 0.94, "c", "Inspection chain and the three hypotheses")
w, h = 21.0, 7.2
xs = [0.5, 25.0, 49.5, 76.0]; rows = {0: 30.5, 1: 17.5, 2: 4.5}
def node(c, r, title, sub, done=True, x=None, ww=w, fill=None):
    x0 = xs[c] if x is None else x; y0 = rows[r]
    bx.add_patch(FancyBboxPatch((x0, y0), ww, h, boxstyle="round,pad=0,rounding_size=1.1",
                 fc=fill or (PALE if done else "white"), ec=NAVY if done else BLUE, lw=0.7,
                 ls="-" if done else (0, (3, 1.6))))
    bx.text(x0 + ww / 2, y0 + h * 0.70, title, ha="center", va="center", fontsize=7, weight="bold", color=NAVY)
    bx.text(x0 + ww / 2, y0 + h * 0.31, sub, ha="center", va="center", fontsize=6.4, color=INK, linespacing=0.95)
def arr(p, q, ls="-", col=NAVY, rad=0):
    bx.add_patch(FancyArrowPatch(p, q, arrowstyle="-|>", mutation_scale=6, lw=0.7, color=col, linestyle=ls,
                                 shrinkA=0, shrinkB=0, connectionstyle=f"arc3,rad={rad}"))
def badge(x, y, k):
    bx.add_patch(Ellipse((x, y), 3.8, 3.8 / ASP, fc=PLUM, ec="white", lw=0.6, zorder=5))
    bx.text(x, y, f"H{k}", ha="center", va="center", fontsize=6.3, color="white", weight="bold", zorder=6)
DASH = (0, (3, 1.6))
# row 0: appearance
node(0, 0, "Detect", "YOLO11n on the\noverhead photo")
node(1, 0, "Segment", "body and contact\nface (U-Net)")
node(2, 0, "Appearance score", "PatchCore $s_a$")
for c in range(2): arr((xs[c] + w, rows[0] + h / 2), (xs[c + 1], rows[0] + h / 2))
# row 1: positioning -> laser
node(0, 1, "Locate on belt", "homography $H$,\nbelt scale $k$")
node(1, 1, "Closed-loop stop", "photo, move, photo,\nfinal move")
node(2, 1, "Laser height map", "one profile per\n$\\Delta y = v/f$", done=False)
arr((xs[0] + w / 2, rows[0]), (xs[0] + w / 2, rows[1] + h))
arr((xs[0] + w, rows[1] + h / 2), (xs[1], rows[1] + h / 2))
arr((xs[1] + w, rows[1] + h / 2), (xs[2], rows[1] + h / 2), ls=DASH, col=BLUE)
badge((xs[1] + w + xs[2]) / 2, rows[1] + h + 2.4, 3)
arr((xs[1] + w * 0.75, rows[0]), (xs[1] + w * 0.75, rows[1] + h), col=GREY)     # contact mask feeds the geometry
# row 2: geometry -> capacity
node(1, 2, "Register to CAD", "ICP residual $\\to$\ndamage geometry $g$", done=False)
node(2, 2, "Capacity model", "$\\hat F = f(g$, CAD,\nmaterial)", done=False)
arr((xs[2] + w / 2, rows[1]), (xs[1] + w * 0.75, rows[2] + h), ls=DASH, col=BLUE)
arr((xs[1] + w, rows[2] + h / 2), (xs[2], rows[2] + h / 2), ls=DASH, col=BLUE)
# ground truth
node(3, 1, "Robot-arm test", "measured load\ncapacity $F$", done=False, ww=23.0, fill="#F1ECF6")
gx = xs[3] + 11.5
arr((xs[2] + w, rows[0] + h / 2), (gx, rows[1] + h), col=PLUM, rad=-0.25)
arr((xs[2] + w, rows[2] + h / 2), (gx, rows[1]), col=PLUM, rad=0.25)
badge(78.6, 31.2, 1); badge(78.6, 10.8, 2)
# legend
ly = 9.6
bx.add_patch(FancyBboxPatch((1, ly), 4.2, 2.6, boxstyle="round,pad=0,rounding_size=0.6", fc=PALE, ec=NAVY, lw=0.7))
bx.text(6.3, ly + 1.3, "built and evaluated", fontsize=6.6, va="center")
bx.add_patch(FancyBboxPatch((1, ly - 4.6), 4.2, 2.6, boxstyle="round,pad=0,rounding_size=0.6", fc="white", ec=BLUE, lw=0.7, ls=DASH))
bx.text(6.3, ly - 3.3, "Stage-2 work", fontsize=6.6, va="center")
bx.add_patch(Ellipse((3.1, ly - 7.9), 3.0, 3.0 / ASP, fc=PLUM, ec="none")); bx.text(6.3, ly - 7.9, "hypothesis tested", fontsize=6.6, va="center")
fig.savefig(OUT)
