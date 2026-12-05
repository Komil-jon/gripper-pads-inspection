"""Figure 1: system diagram. The pad enters the conveyor (not the camera), the camera
and laser sense it on the belt, and every software stage, including the planned
metrology and capacity stages, runs inside the laptop. Connectors are right-angle
polylines that start and end on box edges; the one unavoidable crossing (scanner
power over the outgoing pad) is drawn as a jump. A check at the end reports any
text that overflows its box. The layout runs top to bottom like the station: belt, then
instruments, then the laptop; rows are drawn in belt-at-bottom coordinates and mirrored by Y."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle, Arc
from figstyle import apply, INK, MUTED, NAVY, BLUE, ORANGE, CM
apply()
OUT = sys.argv[1]
PWR = "#7A7F86"; PAD = "#2B2B2B"; SENSE = "#2E8B57"
FILL_OUT = "#EAF1F6"; FILL_IN = "#EEF5EC"; FILL_PC = "#F6F7F9"
B = 0.95                                  # vertical offset leaves room for the legend
Y = lambda y: 11.9 - y                    # mirror: belt at the top, laptop at the bottom
W, H = 16.0, 13.45
fig = plt.figure(figsize=(W * CM, H * CM))
ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, W); ax.set_ylim(0, H); ax.axis("off")
texts = []
DASH = (0, (3.5, 2))

def box(x0, x1, y0, y1, title, body="", dashed=False, fc="white", lw=1.1, z=2):
    y0, y1 = Y(y1) + B, Y(y0) + B
    ax.add_patch(FancyBboxPatch((x0, y0), x1 - x0, y1 - y0, boxstyle="round,pad=0,rounding_size=0.10",
                                lw=lw, ec=NAVY, fc=fc, ls=DASH if dashed else "-", zorder=z))
    if title:
        t1 = ax.text((x0 + x1) / 2, y1 - 0.14, title, ha="center", va="top", fontsize=10, weight="bold", color=INK, zorder=z + 1)
        texts.append((t1, x0, x1, y0, y1))
    if body:
        t2 = ax.text((x0 + x1) / 2, y1 - 0.54, body, ha="center", va="top", fontsize=10, color=INK, linespacing=1.15, zorder=z + 1)
        texts.append((t2, x0, x1, y0, y1))

def tip(p, q, color, lw):
    dx, dy = q[0] - p[0], q[1] - p[1]; n = (dx * dx + dy * dy) ** 0.5
    s = (q[0] - 0.22 * dx / n, q[1] - 0.22 * dy / n)
    ax.annotate("", xy=q, xytext=s, arrowprops=dict(arrowstyle="-|>", color=color, lw=min(lw, 1.4),
                mutation_scale=9 if lw < 2 else 11, shrinkA=0, shrinkB=0), zorder=6)

def line(pts, color, ls="-", lw=1.25, head=True):
    pts = [(x, Y(y) + B) for x, y in pts]
    xs, ys = zip(*pts)
    ax.plot(xs, ys, color=color, lw=lw, ls=ls, solid_capstyle="butt", zorder=5)
    if head: tip(pts[-2], pts[-1], color, lw)

def note(x, y, s, ha="center", va="bottom"):
    ax.text(x, y + B, s, ha=ha, va=va, fontsize=10, color=INK, zorder=7)

# columns
IN = (0.1, 2.75); A = (3.45, 5.95); Bc = (6.4, 9.1); C = (9.75, 12.3); OUTc = (13.25, 15.9)
mid = lambda c: (c[0] + c[1]) / 2
xA, xB, xC = mid(A), mid(Bc), 11.0
# station boundary and headings
ax.text((A[0] + C[1]) / 2, 12.45 + B, "Inspection station", fontsize=10.5, weight="bold", color=INK, ha="center", va="top")
ax.text(mid(IN), 12.45 + B, "Inputs", fontsize=10.5, weight="bold", color=INK, ha="center", va="top")
ax.text(mid(OUTc), 12.45 + B, "Outputs", fontsize=10.5, weight="bold", color=INK, ha="center", va="top")

# laptop with its software stages
box(3.3, 12.55, 6.35, 11.25, "", fc=FILL_PC, lw=1.3, z=1.5)
ax.text(3.45, 0.78 + B, "Laptop:\nstation software", fontsize=10, weight="bold", color=INK, va="bottom", linespacing=1.15, zorder=3)
box(*A, 6.6, 8.5, "Motion", "closed-loop\npositioning")
box(*Bc, 6.6, 8.5, "Vision", "YOLO11n detect\nU-Net segment\nPatchCore score")
box(*C, 6.6, 8.5, "Metrology", "scan vs CAD,\ndamage map", dashed=True)
box(*C, 8.9, 10.5, "Capacity", "FE load\nestimate", dashed=True)
# hardware
box(*A, 4.1, 5.75, "Motor drive", "Arduino Uno,\nTB6600, motor")
box(*Bc, 4.1, 5.75, "Camera", "fixed,\noverhead RGB")
box(*C, 4.1, 5.75, "Laser profiler", "scanCONTROL\n2700/100", dashed=True)
box(A[0], C[1], 1.75, 3.35, "Conveyor belt", "carries the pad past the camera, stops it before\nthe laser line, then moves it under the laser")
# inputs
box(*IN, 8.9, 10.5, "Records", "CAD model,\nmaterial data", fc=FILL_IN)
box(*IN, 6.4, 7.9, "Operator", "start runs,\ncalibrate", fc=FILL_IN)
box(*IN, 4.1, 5.75, "Motor supply", "12 V DC", fc=FILL_IN)
box(*IN, 1.75, 3.35, "Gripper pad", "PLA, rigid or\nflexible resin", fc=FILL_IN)
box(*IN, 0.1, 1.4, "Scanner supply", "24 V DC", fc=FILL_IN)
# outputs
box(*OUTc, 10.3, 11.9, "Condition", "pass, check\nor damaged", fc=FILL_OUT)
box(*OUTc, 8.4, 10.0, "Load capacity", "damage and\nload estimate", dashed=True, fc=FILL_OUT)
box(*OUTc, 1.75, 3.35, "Inspected pad", "for reuse or\nreplacement", fc=FILL_OUT)

# pad (material) flow
line([(IN[1], 2.55), (A[0], 2.55)], PAD, lw=2.2)
line([(C[1], 2.55), (OUTc[0], 2.55)], PAD, lw=2.2)
# sensing: the belt carries the pad under each sensor
line([(xB, 3.35), (xB, 4.1)], SENSE, lw=1.4)
line([(xC, 3.35), (xC, 4.1)], SENSE, ls=DASH, lw=1.4)
# data (blue)
line([(xB, 5.75), (xB, 6.6)], BLUE); note(xB + 0.1, 5.6, "images", ha="left")
line([(xC, 5.75), (xC, 6.6)], BLUE, ls=DASH); note(xC + 0.1, 5.6, "profiles", ha="left")
line([(Bc[0], 7.55), (A[1], 7.55)], BLUE)
line([(Bc[1], 7.55), (C[0], 7.55)], BLUE, ls=DASH)
line([(xC, 8.5), (xC, 8.9)], BLUE, ls=DASH)
line([(IN[1], 9.7), (3.3, 9.7)], BLUE)
line([(xB, 8.5), (xB, 10.85), (OUTc[0], 10.85)], BLUE)   # leaves the top centre of Vision
line([(C[1], 9.2), (OUTc[0], 9.2)], BLUE, ls=DASH)
# control (orange)
line([(IN[1], 7.15), (A[0], 7.15)], ORANGE)
line([(xA, 6.6), (xA, 5.75)], ORANGE); note(xA + 0.1, 5.6, "USB", ha="left")
line([(xA, 4.1), (xA, 3.35)], ORANGE); note(xA + 0.1, 7.95, "drive", ha="left")
# power (grey); scanner power jumps over the outgoing pad
line([(IN[1], 4.9), (A[0], 4.9)], PWR)
XJ, R = 12.62, 0.17
line([(IN[1], 0.75), (XJ, 0.75), (XJ, 2.55 - R)], PWR, head=False)
ax.add_patch(Arc((XJ, Y(2.55) + B), 2 * R, 2 * R, theta1=-90, theta2=90, color=PWR, lw=1.25, zorder=5))
line([(XJ, 2.55 + R), (XJ, 4.9), (C[1], 4.9)], PWR)

# legend (two rows)
items = [(BLUE, "-", 1.4, "data"), (ORANGE, "-", 1.4, "control"), (PWR, "-", 1.4, "power"),
         (PAD, "-", 2.2, "pad"), (SENSE, "-", 1.4, "sensing"), (NAVY, DASH, 1.4, "dashed: semester 2")]
for i, (c, ls, lw, t) in enumerate(items):
    row, col = divmod(i, 3)
    x0 = [0.25, 3.0, 6.0][col]
    y = 0.62 - row * 0.42
    ax.plot([x0, x0 + 0.6], [y, y], color=c, lw=lw, ls=ls)
    ax.text(x0 + 0.72, y, t, fontsize=10, va="center", color=INK)

fig.canvas.draw(); r = fig.canvas.get_renderer(); inv = ax.transData.inverted()
for t, x0, x1, y0, y1 in texts:
    bb = t.get_window_extent(r); (a, b), (c, d) = inv.transform([[bb.x0, bb.y0], [bb.x1, bb.y1]])
    if a < x0 + 0.05 or c > x1 - 0.05 or b < y0 + 0.05:
        print("OVERFLOW:", repr(t.get_text()[:30]), round(a - x0, 2), round(x1 - c, 2), round(b - y0, 2))
fig.savefig(OUT, dpi=300)
print("fig1 done")
