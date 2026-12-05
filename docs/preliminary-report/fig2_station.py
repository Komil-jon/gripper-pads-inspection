"""Figure 2: station CAD. (a) complete station with the shared camera and scanner head;
(b) side view of the head along the belt, to scale, with camera view, laser line and key distances.
Frame: gantry V12 assembly. Head, C920 and scanner envelope: inspection_head_v2 assembly
(same coordinates: X across the belt, Y along belt travel, Z up, belt top Z80)."""
import sys, os, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from stl import load
from glb import load as load_glb
from render import shade
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
from mpl_toolkits.mplot3d import proj3d
from figstyle import apply, INK, LEADER, CM, panel_title
apply()
S, REPO, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
frame = load(REPO + "/hardware/gantry_station_v12/03_REFERENCE/ASSEMBLY_NOT_FOR_PRINT.stl")
G = load_glb(REPO + "/hardware/inspection_head_v2/03_REFERENCE/SHARED_HEAD_ASSEMBLY.glb")
cat = lambda pred: np.concatenate([v for k, v in G.items() if pred(k)])
head = cat(lambda k: k in ("SHARED_BRIDGE_BASE_AND_SHIM", "BRIDGE_UNDERSIDE_KEEPER", "INDEXED_CAMERA_HANGER",
                           "C920_ONE_PIECE_CASSETTE", "C920_FRONT_KEEPER", "SCANNER_BROAD_SIDE_PANEL"))
camera = cat(lambda k: k.startswith("C920_REFERENCE"))
scanner = G["SCANNER_ENVELOPE_NOT_OEM_CAD"]
hardware = cat(lambda k: k.startswith("HARDWARE"))
bridge = cat(lambda k: k.startswith("EXISTING"))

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
SCAN = (0.30, 0.33, 0.37); BELT = (0.25, 0.25, 0.25); DARK = (0.15, 0.15, 0.17); METAL = (0.55, 0.57, 0.60)
fc = frame.mean(1); lower = frame[fc[:, 2] < 290]; upper = frame[fc[:, 2] >= 290]
belt = box(-82, 82, -330, 330, 55, 80, 8, 16)

def render(ax, parts, elev, azim, lims, extra=None):
    tris = np.concatenate([p for p, _ in parts]); cols = np.concatenate([shade(p, c) for p, c in parts])
    cols = np.c_[cols, np.ones(len(cols))]
    if extra is not None:                      # extra faces with their own RGBA, depth-sorted with the rest
        tris = np.concatenate([tris, extra[0]]); cols = np.concatenate([cols, extra[1]])
    ax.add_collection3d(Poly3DCollection(tris, facecolors=cols, edgecolors="none"))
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

fig = plt.figure(figsize=(16 * CM, 10.4 * CM))
# (a) complete station
LASER_Y, HW = 55.0, 82.0                                            # laser plane across the full belt width
fan = np.array([[(0, LASER_Y, 495), (-HW, LASER_Y, 80.6), (HW, LASER_Y, 80.6)]], float)
strip = box(-HW, HW, LASER_Y - 3.0, LASER_Y + 3.0, 80.2, 81.5, 8, 1)
laser = (np.concatenate([fan, strip]), np.r_[[[0.78, 0.16, 0.16, 0.22]], np.tile([[0.78, 0.16, 0.16, 1.0]], (len(strip), 1))])
ax1 = fig.add_axes([0.0, 0.0, 0.50, 0.9], projection="3d")
render(ax1, [(belt, BELT), (lower, TEAL), (upper, GREY), (head, ORANGE), (camera, DARK), (scanner, SCAN), (hardware, METAL)],
       16, -52, ((-250, 250), (-330, 330), (0, 600)), extra=laser)

# (b) side view along the belt (viewer at +X: belt travel to the right), orthographic, to scale
ax2 = fig.add_axes([0.53, 0.03, 0.46, 0.86]); ax2.set_aspect("equal"); ax2.axis("off")
side = [(bridge, GREY), (head, ORANGE), (hardware, METAL), (camera, DARK), (scanner, SCAN)]
tris = np.concatenate([p for p, _ in side]); cols = np.concatenate([shade(p, c, light=np.array([0.9, -0.3, 0.5])) for p, c in side])
order = np.argsort(tris[:, :, 0].mean(1))          # far side (small X) first
ax2.add_collection(PolyCollection(tris[order][:, :, 1:], facecolors=cols[order], edgecolors=cols[order], linewidths=0.15))

LY, PAD = 55.0, 15.0
ax2.add_patch(plt.Rectangle((LY - 20, 80), 40, PAD, fc="#E39A4A", ec=INK, lw=0.5))                 # pad under the laser
# camera view along the belt (C920 vertical field of view, about 43 degrees)
half = np.tan(np.radians(70.4 / 2))                         # C920 wide (70 deg) axis along the belt
BX0 = -300                                                  # belt and view both cut at the panel edge
ax2.add_patch(plt.Rectangle((BX0, 55), 235 - BX0, 25, fc="#3f4044", ec="none"))
ax2.add_patch(plt.Polygon([[-129, 430], [-129 - half * 350, 80], [-129 + half * 350, 80]], closed=True,
                          fc="#2D6FA3", alpha=0.10, ec="#2D6FA3", ls=(0, (3, 2)), lw=0.7))
ax2.plot([LY, LY], [495, 80 + PAD], color="#C62828", lw=1.3)                                        # laser plane
ax2.set_xlim(-300, 335); ax2.set_ylim(15, 630)
def dim_h(x0, x1, y, text, ty):
    ax2.annotate("", xy=(x1, y), xytext=(x0, y), arrowprops=dict(arrowstyle="<|-|>", color=INK, lw=0.7, mutation_scale=7, shrinkA=0, shrinkB=0))
    ax2.text((x0 + x1) / 2, ty, text, ha="center", va="bottom", fontsize=10, color=INK)
def dim_v(x, y0, y1, text, side="right"):
    ax2.annotate("", xy=(x, y1), xytext=(x, y0), arrowprops=dict(arrowstyle="<|-|>", color=INK, lw=0.7, mutation_scale=7, shrinkA=0, shrinkB=0))
    ax2.text(x + (6 if side == "right" else -6), (y0 + y1) / 2, text, ha="left" if side == "right" else "right", va="center", fontsize=10, color=INK)
for x, y0, y1 in [(-129, 430, 412), (LY, 495, 512)]:
    ax2.plot([x, x], [y0, y1], color=LEADER, lw=0.6)
dim_h(-129, LY, 260, "184 mm", 266)
dim_v(-285, 80, 430, "350 mm")
ax2.plot([-291, -129], [430, 430], color=LEADER, lw=0.6, ls=(0, (2, 2)))
dim_v(245, 95, 495, "400 mm", "left")
ax2.plot([LY + 30, 251], [495, 495], color=LEADER, lw=0.6, ls=(0, (2, 2))); ax2.plot([LY + 20, 251], [95, 95], color=LEADER, lw=0.6, ls=(0, (2, 2)))
def lab(x, y, text, tx, ty, ha="left"):
    ax2.annotate(text, xy=(x, y), xytext=(tx, ty), ha=ha, va="center", fontsize=10, color=INK,
                 arrowprops=dict(arrowstyle="-", color=LEADER, lw=0.7, shrinkA=2, shrinkB=0))
    ax2.plot([x], [y], "o", ms=2.2, color=LEADER)
lab(-154, 480, "camera", -250, 480, "center")       # body of the C920, left of its printed cassette
lab(120, 540, "laser scanner", 190, 612, "center")
lab(-85, 512, "shared printed head", -150, 612, "center")
lab(LY, 400, "laser line", 85, 425)
ax2.text(LY, 48, "pad", ha="center", va="top", fontsize=10, color=INK)
ax2.annotate("", xy=(-170, 30), xytext=(-255, 30), annotation_clip=False,
             arrowprops=dict(arrowstyle="-|>", color="#0F4761", lw=1.2, mutation_scale=9))
ax2.text(-160, 30, "belt travel", ha="left", va="center", fontsize=10, color=INK)
fig.canvas.draw()
panel_title(fig, 0.01, 0.955, "(a)", "Complete station over the conveyor")
panel_title(fig, 0.54, 0.955, "(b)", "Side view of the shared head")
label(ax1, fig, (0, -260, 80), "conveyor belt", 0.12, 0.07)
label(ax1, fig, (-150, -46, 180), "printed stand", 0.03, 0.30, "left")
label(ax1, fig, (-150, 0, 515), "top profile", 0.03, 0.66, "left")
label(ax1, fig, (0, -130, 455), "camera", 0.12, 0.83)
label(ax1, fig, (0, 120, 568), "laser scanner", 0.36, 0.86)
label(ax1, fig, (35, LASER_Y, 80), "laser line", 0.40, 0.20)
fig.savefig(OUT, dpi=300, facecolor="white")
