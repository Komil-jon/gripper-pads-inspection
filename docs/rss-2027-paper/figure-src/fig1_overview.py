"""Fig. 1: (a) the inspection cell (CAD render), (b) the inspection chain with the three
hypotheses marked. Solid blocks are built and evaluated; dashed blocks are Stage-2 work."""
import sys, os, numpy as np
REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../.."))
PR = os.path.join(REPO, "docs/preliminary-report")
sys.path.insert(0, PR)
from stl import load
from render import shade
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
from mpl_toolkits.mplot3d import proj3d
from pstyle import *
apply()
OUT = sys.argv[1]

frame = load(REPO + "/hardware/gantry_station_v12/03_REFERENCE/ASSEMBLY_NOT_FOR_PRINT.stl")
cam = np.load(PR + "/cam_v7.npy") + np.array([0, 0, 240.0])
def box(x0, x1, y0, y1, z0, z1, nx=1, ny=1):
    out = []; xs = np.linspace(x0, x1, nx + 1); ys = np.linspace(y0, y1, ny + 1)
    for i in range(nx):
        for j in range(ny):
            a, b, c, d = xs[i], xs[i + 1], ys[j], ys[j + 1]
            v = np.array([[x, y, z] for x in (a, b) for y in (c, d) for z in (z0, z1)])
            for q in [(0,1,3,2),(4,5,7,6),(0,1,5,4),(2,3,7,6),(0,2,6,4),(1,3,7,5)]:
                out += [[v[q[0]], v[q[1]], v[q[2]]], [v[q[0]], v[q[2]], v[q[3]]]]
    return np.array(out, float)
fc = frame.mean(1); lower = frame[fc[:, 2] < 290]; upper = frame[fc[:, 2] >= 290]
belt = box(-82, 82, -330, 330, 55, 80, 8, 16)
camera_body = box(-18, 18, -150, -114, 487, 513)
pad = box(-12, 12, -40, 0, 80, 92)
TEAL = (0.22, 0.40, 0.47); GREYC = (0.70, 0.71, 0.73); ORANGEC = (0.90, 0.55, 0.22)
BELTC = (0.25, 0.25, 0.25); DARK = (0.15, 0.15, 0.17); PADC = (0.93, 0.93, 0.90)

fig = plt.figure(figsize=(FULL, 2.55))
ax = fig.add_axes([-0.035, -0.02, 0.33, 1.0], projection="3d")
parts = [(belt, BELTC), (lower, TEAL), (upper, GREYC), (cam, ORANGEC), (camera_body, DARK), (pad, PADC)]
tris = np.concatenate([p for p, _ in parts]); cols = np.concatenate([shade(p, c) for p, c in parts])
ax.add_collection3d(Poly3DCollection(tris, facecolors=np.c_[cols, np.ones(len(cols))], edgecolors="none"))
sc = (-6.5, 66.5, 62.2, 237.8, 495, 564)
V = [(x, y, z) for x in sc[:2] for y in sc[2:4] for z in sc[4:]]
for i in range(8):
    for j in range(i + 1, 8):
        if sum(a != b for a, b in zip(V[i], V[j])) == 1:
            ax.plot(*zip(V[i], V[j]), color=NAVY, lw=0.7, ls=(0, (3, 2)))
# laser sheet (planned) and camera view cone
ax.set_xlim(-250, 250); ax.set_ylim(-330, 330); ax.set_zlim(0, 600)
ax.set_box_aspect((500, 660, 600)); ax.view_init(16, -52); ax.axis("off")
fig.canvas.draw()
def lab(p3, text, tx, ty, ha="left"):
    x, y, _ = proj3d.proj_transform(*p3, ax.get_proj())
    xf, yf = fig.transFigure.inverted().transform(ax.transData.transform((x, y)))
    ex = tx + (0.004 if ha == "right" else -0.004)
    fig.add_artist(plt.Line2D([xf, ex], [yf, ty], color=LEADER, lw=0.5, transform=fig.transFigure))
    fig.add_artist(plt.Circle((xf, yf), 0.0022, color=LEADER, transform=fig.transFigure))
    fig.text(tx, ty, text, ha=ha, va="center", fontsize=7.5, linespacing=1.0)
lab((0, -132, 487), "overhead\ncamera", 0.085, 0.80, "right")
lab((30, 150, 564), "laser profiler\n(Stage 2)", 0.215, 0.90)
lab((0, -20, 92), "pad", 0.06, 0.40, "right")
lab((0, -280, 70), "conveyor\nbelt", 0.075, 0.13, "right")
lab((-80, 0, 520), "printed\ngantry", 0.235, 0.60)
fig.text(0.005, 0.965, "(a)", weight="bold", fontsize=8, va="top")
fig.text(0.035, 0.965, "Inspection cell", fontsize=8, va="top")

# ---- (b) inspection chain ----
bx = fig.add_axes([0.305, 0.0, 0.695, 1.0]); bx.set_xlim(0, 100); bx.set_ylim(0, 37); bx.axis("off")
fig.text(0.31, 0.965, "(b)", weight="bold", fontsize=8, va="top")
fig.text(0.34, 0.965, "Inspection chain and the hypotheses it tests", fontsize=8, va="top")
def node(x, y, w, h, title, sub, done=True, fill=None):
    fcol = fill or ("#EEF3F7" if done else "white")
    bx.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.25,rounding_size=0.8",
                 fc=fcol, ec=NAVY if done else BLUE, lw=0.8, ls="-" if done else (0, (3, 2))))
    bx.text(x + w / 2, y + h * 0.66, title, ha="center", va="center", fontsize=7, weight="bold", color=NAVY)
    bx.text(x + w / 2, y + h * 0.28, sub, ha="center", va="center", fontsize=6.4, color=INK, linespacing=1.0)
def arrow(x0, y0, x1, y1, col=BLUE, ls="-", cs="arc3"):
    bx.add_patch(FancyArrowPatch((x0, y0), (x1, y1), arrowstyle="-|>", mutation_scale=7, lw=0.8, color=col,
                                 linestyle=ls, shrinkA=0, shrinkB=0, connectionstyle=cs))
h = 5.8; w = 17.0
# row 1: appearance branch (built)
y1 = 25.5
node(0.5, y1, w, h, "Camera image", "12 MP, 35 cm")
node(20.5, y1, w, h, "Detect", "YOLO11n box")
node(40.5, y1, w, h, "Segment", "U-Net body and\ncontact face")
node(60.5, y1, w, h, "Appearance score", "PatchCore $s_a$")
for xa in (17.5, 37.5, 57.5): arrow(xa + 0.3, y1 + h / 2, xa + 2.7, y1 + h / 2)
# row 2: positioning (built) -> laser (stage 2)
y2 = 14.0
node(20.5, y2, w, h, "Locate on belt", "homography $H$,\nbelt scale $k$")
node(40.5, y2, w, h, "Closed-loop stop", "approach, re-image,\ncorrect, reverse")
node(60.5, y2, w, h, "Laser height map", "profile every\n$\\Delta y = v/f$", done=False)
arrow(29.0, y1 - 0.3, 29.0, y2 + h + 0.3)
arrow(37.8, y2 + h / 2, 40.2, y2 + h / 2); arrow(57.8, y2 + h / 2, 60.2, y2 + h / 2, ls=(0, (3, 2)))
# row 3: geometry -> capacity (stage 2)
y3 = 2.5
node(40.5, y3, w, h, "Register to CAD", "ICP, residual $\\to$\ndamage geometry $g$", done=False)
node(60.5, y3, w, h, "Capacity model", "$\\hat F = f(g$, CAD,\nmaterial$)$", done=False)
arrow(69.0, y2 - 0.3, 49.0, y3 + h + 0.3, ls=(0, (3, 2)), cs="arc3,rad=0")
arrow(57.8, y3 + h / 2, 60.2, y3 + h / 2, ls=(0, (3, 2)))
arrow(49.0, y1 - 0.3, 49.0, y2 + h + 0.3, col=GREY)  # contact mask restricts the scan analysis
bx.text(49.8, y1 - 2.9, "contact\nmask", fontsize=6.3, color=MUTED, va="center", linespacing=0.95)
# ground truth
node(82.8, y3 + 5.75, 16.6, h, "Robot-arm test", "measured\nload capacity $F$", done=False, fill="#FBF1EA")
# hypothesis links
def hyp(x0, y0, x1, y1, label, lx, ly):
    arrow(x0, y0, x1, y1, col=RED, cs="arc3,rad=0")
    bx.text(lx, ly, label, color=RED, fontsize=7.5, weight="bold", ha="center", va="center",
            bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none"))
hyp(77.8, y1 + h / 2, 91, y3 + 5.75 + h + 0.4, "H1", 86.5, 24.0)
hyp(77.8, y3 + h / 2, 82.5, y3 + 5.75 + 1.2, "H2", 81.5, 3.6)
bx.text(59.0, y2 + h + 0.8, "H3", color=RED, fontsize=7.5, weight="bold", ha="center")
# legend
bx.add_patch(FancyBboxPatch((1, 4.2), 3.5, 1.8, boxstyle="round,pad=0.1", fc="#EEF3F7", ec=NAVY, lw=0.8))
bx.text(5.5, 5.1, "built and evaluated here", fontsize=6.8, va="center")
bx.add_patch(FancyBboxPatch((1, 1.0), 3.5, 1.8, boxstyle="round,pad=0.1", fc="white", ec=BLUE, lw=0.8, ls=(0, (3, 2))))
bx.text(5.5, 1.9, "Stage-2 work", fontsize=6.8, va="center")
bx.plot([1, 4.5], [8.3, 8.3], color=RED, lw=0.9); bx.text(5.5, 8.3, "hypothesis test", fontsize=6.8, va="center")
fig.savefig(OUT, dpi=600)
