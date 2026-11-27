"""Figure 1: system diagram on an orthogonal grid. Every connector is a
right-angle polyline that starts and ends exactly on a box edge, and no two
connectors cross. A check at the end reports any text that overflows its box."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle
from figstyle import apply, INK, MUTED, NAVY, BLUE, ORANGE, CM
apply()
OUT = sys.argv[1]
PWR = "#7A7F86"; FILL_OUT = "#EAF1F6"; B = 0.55          # vertical offset leaves room for the legend
W, H = 16.0, 12.9
fig = plt.figure(figsize=(W * CM, H * CM))
ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, W); ax.set_ylim(0, H); ax.axis("off")
texts = []

def box(x0, x1, y0, y1, title, body="", dashed=False, fc="white"):
    y0 += B; y1 += B
    ax.add_patch(FancyBboxPatch((x0, y0), x1 - x0, y1 - y0, boxstyle="round,pad=0,rounding_size=0.10",
                                lw=1.1, ec=NAVY, fc=fc, ls=(0, (3.5, 2)) if dashed else "-", zorder=2))
    t1 = ax.text((x0 + x1) / 2, y1 - 0.16, title, ha="center", va="top", fontsize=10, weight="bold", color=NAVY, zorder=3)
    texts.append((t1, x0, x1, y0, y1))
    if body:
        t2 = ax.text((x0 + x1) / 2, y1 - 0.56, body, ha="center", va="top", fontsize=10, color=INK, linespacing=1.2, zorder=3)
        texts.append((t2, x0, x1, y0, y1))

def line(pts, color, dashed=False, head=True, both=False, lw=1.25):
    pts = [(x, y + B) for x, y in pts]
    ls = (0, (3.5, 2)) if dashed else "-"
    xs, ys = zip(*pts)
    ax.plot(xs, ys, color=color, lw=lw, ls=ls, solid_capstyle="butt", zorder=1.5)
    def tip(p, q):
        dx, dy = q[0] - p[0], q[1] - p[1]; n = (dx * dx + dy * dy) ** 0.5
        p = (q[0] - 0.22 * dx / n, q[1] - 0.22 * dy / n)
        ax.annotate("", xy=q, xytext=p, arrowprops=dict(arrowstyle="-|>", color=color, lw=lw,
                    mutation_scale=9, shrinkA=0, shrinkB=0), zorder=1.6)
    if head: tip(pts[-2], pts[-1])
    if both: tip(pts[1], pts[0])

def note(x, y, s, color, ha="center", va="bottom"):
    ax.text(x, y + B, s, ha=ha, va=va, fontsize=10, color=color, zorder=3,
            )

# columns
IN = (0.1, 2.75); A = (3.3, 5.75); Bc = (6.35, 9.25); C = (9.85, 12.55); OUTc = (13.25, 15.9)
# station boundary and headings
ax.add_patch(Rectangle((3.05, 0.35 + B), 9.75, 11.55, fill=False, ec=MUTED, lw=0.8, ls=(0, (1, 2.2)), zorder=1))
ax.text(3.18, 11.83 + B, "Inspection station", fontsize=10, color=MUTED, va="top")
ax.text(sum(IN) / 2, 12.25 + B, "Inputs", fontsize=10.5, weight="bold", color=NAVY, ha="center", va="top")
ax.text(sum(OUTc) / 2, 12.25 + B, "Outputs", fontsize=10.5, weight="bold", color=NAVY, ha="center", va="top")
# inputs
box(*IN, 10.45, 11.55, "Scanner power")
box(*IN, 8.0, 9.8, "Gripper pad", "PLA, rigid or\nflexible resin")
box(*IN, 5.6, 7.4, "Records", "CAD, material,\nprint settings")
box(*IN, 3.2, 5.0, "Operator", "commands,\ncalibration")
box(*IN, 0.9, 2.6, "Motor power", "12 V supply")
# station blocks
box(*A, 8.0, 9.8, "Camera", "fixed,\noverhead RGB")
box(*Bc, 4.2, 10.8, "Laptop", "YOLO11n detect\nU-Net segment\nPatchCore score\n\nmotion planning\nscan analysis\nrun records")
box(*C, 9.0, 10.8, "Laser profiler", "scanCONTROL\n2700/100", dashed=True)
box(*C, 6.2, 8.0, "Metrology", "scan vs CAD,\ncrack map", dashed=True)
box(*C, 3.0, 5.0, "Capacity", "FEA on CAD\nwith measured\ndamage", dashed=True)
box(*A, 0.9, 2.6, "Arduino Uno", "safe, bounded\nmoves")
box(*Bc, 0.9, 2.6, "Stepper drive", "TB6600 driver\nand motor")
box(*C, 0.9, 2.6, "Conveyor belt", "stop line, then\n5 mm/s scan")
# outputs
box(*OUTc, 7.7, 9.5, "Location", "box, contact\nmask, score", fc=FILL_OUT)
box(*OUTc, 5.0, 6.8, "Damage", "crack density,\ndepth, shape", dashed=True, fc=FILL_OUT)
box(*OUTc, 2.0, 3.8, "Condition", "rating and\nload capacity", dashed=True, fc=FILL_OUT)

# data (blue)
line([(IN[1], 8.9), (A[0], 8.9)], BLUE)
line([(A[1], 8.9), (Bc[0], 8.9)], BLUE)
line([(C[0], 9.9), (Bc[1], 9.9)], BLUE, dashed=True)
line([(IN[1], 6.5), (Bc[0], 6.5)], BLUE)
line([(Bc[1], 8.5), (OUTc[0], 8.5)], BLUE); note((C[0] + C[1]) / 2, 8.56, "inspection JSON", BLUE)
line([(Bc[1], 7.1), (C[0], 7.1)], BLUE, dashed=True)
line([(C[1], 6.5), (OUTc[0], 6.5)], BLUE, dashed=True)
line([(11.2, 6.2), (11.2, 5.0)], BLUE, dashed=True)
line([(C[1], 3.5), (OUTc[0], 3.5)], BLUE, dashed=True)
line([(14.575, 5.0), (14.575, 3.8)], BLUE, dashed=True)
# control (orange)
line([(IN[1], 4.6), (Bc[0], 4.6)], ORANGE)
line([(7.0, 4.2), (7.0, 3.25), (4.525, 3.25), (4.525, 2.6)], ORANGE, both=True)
note(5.75, 3.31, "USB", ORANGE)
line([(A[1], 1.75), (Bc[0], 1.75)], ORANGE)
line([(Bc[1], 1.75), (C[0], 1.75)], ORANGE)
# power (grey)
line([(1.425, 0.9), (1.425, 0.55), (7.8, 0.55), (7.8, 0.9)], PWR)
line([(IN[1], 11.0), (11.2, 11.0), (11.2, 10.8)], PWR)
# legend
for i, (c, ls, t) in enumerate([(BLUE, "-", "data"), (ORANGE, "-", "control"), (PWR, "-", "power"),
                                (NAVY, (0, (3.5, 2)), "dashed block: semester 2")]):
    x0 = 0.25 + i * 2.35
    ax.plot([x0, x0 + 0.6], [0.28, 0.28], color=c, lw=1.4, ls=ls)
    ax.text(x0 + 0.72, 0.28, t, fontsize=10, va="center", color=INK)

fig.canvas.draw(); r = fig.canvas.get_renderer(); inv = ax.transData.inverted()
for t, x0, x1, y0, y1 in texts:
    bb = t.get_window_extent(r); (a, b), (c, d) = inv.transform([[bb.x0, bb.y0], [bb.x1, bb.y1]])
    if a < x0 + 0.05 or c > x1 - 0.05 or b < y0 + 0.05:
        print("OVERFLOW:", repr(t.get_text()[:30]), round(a - x0, 2), round(x1 - c, 2), round(b - y0, 2))
fig.savefig(OUT, dpi=300)
print("fig1 done")
