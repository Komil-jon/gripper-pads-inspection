"""Figure 2: station CAD. (a) complete station; (b) exploded camera-holder stack.
Camera holder geometry comes from the V7 assembly reference, raised by the
240 mm the new lower stands add. Scanner shown at its design envelope."""
import sys, os, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from stl import load
from render import shade
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
from mpl_toolkits.mplot3d import proj3d
from figstyle import apply, INK, LEADER, CM, panel_title
apply()
S, REPO, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
W = os.path.dirname(os.path.abspath(__file__))
frame = load(REPO + "/hardware/gantry_station_v12/03_REFERENCE/ASSEMBLY_NOT_FOR_PRINT.stl")
cam = np.load(W + "/cam_v7.npy") + np.array([0, 0, 240.0])
cc = cam.mean(1)
clamp = cam[cc[:, 2] > 514]; shim = cam[(cc[:, 2] > 502) & (cc[:, 2] <= 514)]; keeper = cam[cc[:, 2] <= 486]

def box(x0, x1, y0, y1, z0, z1, nx=1, ny=1):
    out = []
    xs = np.linspace(x0, x1, nx + 1); ys = np.linspace(y0, y1, ny + 1)
    for i in range(nx):
        for j in range(ny):
            a, b, c, d = xs[i], xs[i + 1], ys[j], ys[j + 1]
            v = np.array([[x, y, z] for x in (a, b) for y in (c, d) for z in (z0, z1)])
            for q in [(0,1,3,2),(4,5,7,6),(0,1,5,4),(2,3,7,6),(0,2,6,4),(1,3,7,5)]:
                out += [[v[q[0]], v[q[1]], v[q[2]]], [v[q[0]], v[q[2]], v[q[3]]]]
    return np.array(out, float)

GREY = (0.70, 0.71, 0.73); TEAL = (0.22, 0.40, 0.47); ORANGE = (0.90, 0.55, 0.22)
NAVY = (0.12, 0.24, 0.36); BELT = (0.25, 0.25, 0.25); DARK = (0.15, 0.15, 0.17)
fc = frame.mean(1); lower = frame[fc[:, 2] < 290]; upper = frame[fc[:, 2] >= 290]
belt = box(-82, 82, -330, 330, 55, 80, 8, 16)
camera_body = box(-18, 18, -150, -114, 487, 513)
scanner = box(-6.5, 66.5, 62.2, 237.8, 495, 564, 2, 4)

def render(ax, parts, elev, azim, lims, ghosts=()):
    tris = np.concatenate([p for p, _ in parts]); cols = np.concatenate([shade(p, c) for p, c in parts])
    cols = np.c_[cols, np.ones(len(cols))]
    ax.add_collection3d(Poly3DCollection(tris, facecolors=cols, edgecolors="none"))
    for (bx0, bx1, by0, by1, bz0, bz1), col in ghosts:
        V = [(x, y, z) for x in (bx0, bx1) for y in (by0, by1) for z in (bz0, bz1)]
        for i in range(8):
            for j in range(i + 1, 8):
                if sum(a != b for a, b in zip(V[i], V[j])) == 1:
                    ax.plot(*zip(V[i], V[j]), color=col, lw=0.9, ls=(0, (3, 2)))
    (x0, x1), (y0, y1), (z0, z1) = lims
    ax.set_xlim(x0, x1); ax.set_ylim(y0, y1); ax.set_zlim(z0, z1)
    ax.set_box_aspect((x1 - x0, y1 - y0, z1 - z0)); ax.view_init(elev, azim); ax.axis("off")

def to_fig(ax, fig, p):
    x, y, _ = proj3d.proj_transform(*p, ax.get_proj())
    return fig.transFigure.inverted().transform(ax.transData.transform((x, y)))

def label(ax, fig, p3, text, tx, ty, ha="center"):
    xf, yf = to_fig(ax, fig, p3)
    fig.add_artist(plt.Line2D([xf, tx], [yf, ty], color=LEADER, lw=0.7, transform=fig.transFigure))
    fig.add_artist(plt.Circle((xf, yf), 0.0035, color=LEADER, transform=fig.transFigure))
    va = "bottom" if ty > yf else "top"
    fig.text(tx, ty + (0.005 if va == "bottom" else -0.005), text, ha=ha, va=va, color=INK, fontsize=10)

fig = plt.figure(figsize=(16 * CM, 9.4 * CM))
ax1 = fig.add_axes([0.0, 0.0, 0.52, 0.9], projection="3d")
render(ax1, [(belt, BELT), (lower, TEAL), (upper, GREY), (keeper, ORANGE), (shim, ORANGE), (clamp, ORANGE),
             (camera_body, DARK)], 16, -52, ((-250, 250), (-330, 330), (0, 600)),
       ghosts=[((-6.5, 66.5, 62.2, 237.8, 495, 564), "#0F4761")])
from matplotlib.patches import Rectangle, Polygon as P2
ax2 = fig.add_axes([0.53, 0.04, 0.47, 0.84]); ax2.set_aspect("equal"); ax2.axis("off")
ax2.set_xlim(-180, 172); ax2.set_ylim(385, 575)
def rect(x0, x1, z0, z1, fcol, ec="#3d4650", lw=0.6, **kw):
    ax2.add_patch(Rectangle((x0, z0), x1 - x0, z1 - z0, fc=fcol, ec=ec, lw=lw, **kw))
O = "#E68C38"; G = "#B4B6BA"; G2 = "#CDD0D4"
rect(-24, -19, 485, 515, G2); rect(19, 24, 485, 515, G2)          # splice plates
rect(-19, 19, 485, 503, G)                                         # beam section
rect(-18.6, 18.6, 503, 515, O)                                     # shim
rect(-40, 40, 515, 539, O); rect(-151, -40, 515, 525, O)           # clamp and arm
rect(-40, 40, 477, 485, O)                                         # keeper
for y in (-32, 32):
    rect(y - 2.5, y + 2.5, 470, 546, "#5b6670", ec="none")         # M5 bolts
    rect(y - 5, y + 5, 468, 472, "#5b6670", ec="none"); rect(y - 5, y + 5, 544, 548, "#5b6670", ec="none")
rect(-148, -118, 483, 515, "#26282c", ec="none")                   # camera body
rect(-138, -128, 476, 483, "#26282c", ec="none")                   # lens
ax2.add_patch(P2([[-133, 476], [-163, 405], [-103, 405]], closed=True, fc="#2D6FA3", alpha=0.10, ec="#2D6FA3", ls="--", lw=0.7))
ax2.text(-133, 398, "view to belt", ha="center", va="bottom", fontsize=10, color="#5B6670")
def lab(x, y, text, tx, ty, ha="left"):
    ax2.annotate(text, xy=(x, y), xytext=(tx, ty), ha=ha, va="center", fontsize=10, color=INK,
                 arrowprops=dict(arrowstyle="-", color=LEADER, lw=0.7, shrinkA=2, shrinkB=0))
    ax2.plot([x], [y], "o", ms=2.2, color=LEADER)
lab(-100, 520, "camera arm", -95, 556, "center")
lab(-148, 505, "camera", -150, 538, "center")
lab(36, 532, "top clamp", 64, 562)
lab(8, 509, "shim (12 mm)", 64, 537)
lab(21.5, 500, "splice plate", 64, 512)
lab(8, 491, "profile beam", 64, 487)
lab(30, 481, "keeper", 64, 462)
lab(33, 466, "M5 bolt", 64, 437)
fig.canvas.draw()
panel_title(fig, 0.01, 0.955, "(a)", "Complete station over the conveyor")
panel_title(fig, 0.54, 0.955, "(b)", "Section through the camera holder")
label(ax1, fig, (0, -260, 80), "conveyor belt", 0.12, 0.08)
label(ax1, fig, (-150, -46, 180), "printed stand", 0.03, 0.30, "left")
label(ax1, fig, (-60, 0, 518), "top profile", 0.03, 0.64, "left")
label(ax1, fig, (0, -60, 539), "camera holder", 0.20, 0.86)
label(ax1, fig, (30, 150, 564), "laser scanner\n(metal support not shown)", 0.43, 0.76)
fig.savefig(OUT, dpi=300, facecolor="white")
