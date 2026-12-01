"""Problem formulation in a picture: (a) the load case l = (N, d) of a parallel-jaw grip on a
counterpart block, with the three load directions; (b) the damage geometry g taken from a laser
height map: a cut's orientation relative to d on the contact face, and its depth and the
remaining thickness in section. Schematic, not to scale."""
import sys, numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, FancyArrowPatch, Circle, Polygon, Arc
from pstyle import *
apply()
OUT = sys.argv[1]
JAW = "#C9CED3"; PADC = "#9DB7D3"; BLOCK = "#F1ECE2"

def arrow(ax, p, q, col=INK, lw=0.8, ms=7, style="-|>"):
    ax.add_patch(FancyArrowPatch(p, q, arrowstyle=style, mutation_scale=ms, lw=lw, color=col, shrinkA=0, shrinkB=0))

fig = plt.figure(figsize=(COL, 1.5))
# ---------------- (a) load case ----------------
a = fig.add_axes([0.0, 0.0, 0.47, 0.86]); a.set_xlim(-9, 59); a.set_ylim(-6, 46); a.set_aspect("equal"); a.axis("off")
a.add_patch(Rectangle((0, 2), 8, 40, fc=JAW, ec=MUTED, lw=0.5))            # left jaw
a.add_patch(Rectangle((42, 2), 8, 40, fc=JAW, ec=MUTED, lw=0.5))           # right jaw
a.add_patch(Rectangle((8, 8), 5, 28, fc=PADC, ec=NAVY, lw=0.6))            # pad under test
a.add_patch(Rectangle((37, 8), 5, 28, fc=PADC, ec=NAVY, lw=0.6, alpha=0.55))
a.add_patch(Rectangle((13, 4), 24, 36, fc=BLOCK, ec=MUTED, lw=0.5))        # counterpart block
for y in (16, 28):                                                          # preload
    arrow(a, (-8, y), (-0.4, y), NAVY); arrow(a, (58, y), (50.4, y), NAVY)
a.text(-5, 31.5, "$N$", ha="center", fontsize=8, color=NAVY); a.text(55, 31.5, "$N$", ha="center", fontsize=8, color=NAVY)
c = (25, 22)
arrow(a, c, (25, 35.5), RED, 1.0)                                             # shear along the pad
a.text(26.3, 34.5, "along", fontsize=6.6, color=RED, va="center")
arrow(a, c, (15.2, 22), RED, 1.0)                                             # normal, into the pad under test
a.text(17.0, 19.2, "normal", fontsize=6.6, color=RED, ha="left", va="top")
a.add_patch(Circle(c, 1.7, fc="white", ec=RED, lw=0.9)); a.add_patch(Circle(c, 0.5, fc=RED, ec="none"))
a.text(27.2, 23.4, "across", fontsize=6.6, color=RED, va="bottom")
a.text(25, 7.2, "counterpart\nblock", ha="center", fontsize=6.4, color=MUTED, linespacing=0.95)
a.annotate("pad $i$", xy=(10.5, 34), xytext=(10.5, 44.5), fontsize=7, ha="center", va="center",
           arrowprops=dict(arrowstyle="-", color=LEADER, lw=0.5))
a.text(4, -1.6, "jaw", ha="center", va="top", fontsize=6.4, color=MUTED)
a.text(25, -1.6, "load $F$ along $\\mathbf{d}$", ha="center", va="top", fontsize=7, color=RED)
tag(fig, 0.0, 0.93, "a", "Load case $\\ell=(N,\\mathbf{d})$")

# ---------------- (b) damage geometry ----------------
b = fig.add_axes([0.50, 0.0, 0.50, 0.86]); b.set_xlim(-2, 52); b.set_ylim(-6, 35); b.set_aspect("equal"); b.axis("off")
# top view of the contact face
X0, Y0, L, Wd = 2, 15, 34, 15
b.add_patch(Rectangle((X0, Y0), L, Wd, fc=PALE, ec=NAVY, lw=0.6))
b.add_patch(Polygon([[14, 17.2], [17.2, 17.2], [26.2, 27.8], [23.0, 27.8]], fc=RED_T, ec="none"))  # damaged region
b.plot([15.6, 24.6], [17.2, 27.8], color=RED, lw=1.1)                                               # cut
arrow(b, (X0 + L + 1.5, Y0 + Wd / 2), (X0 + L + 10, Y0 + Wd / 2), INK, 0.8)
b.text(X0 + L + 10.6, Y0 + Wd / 2, "$\\mathbf{d}$", va="center", fontsize=8)
b.plot([15.6, 27], [17.2, 17.2], color=MUTED, lw=0.5, ls=(0, (2, 1.5)))
b.add_patch(Arc((15.6, 17.2), 11, 11, theta1=0, theta2=np.degrees(np.arctan2(10.6, 9.0)), color=INK, lw=0.6))
b.text(22.2, 19.0, "$\\theta$", fontsize=7.5)
b.text(X0, Y0 + Wd + 0.8, "contact face, top view", fontsize=6.2, color=MUTED, va="bottom")
b.plot([X0 - 1, X0 + L + 1], [Y0 + 4.4] * 2, color=MUTED, lw=0.5, ls=(0, (5, 1.5, 1, 1.5)))
b.text(X0 + L + 1.2, Y0 + 4.4, "A", fontsize=6.2, color=MUTED, va="center")
# section A-A through the cut
T, Sy = 8.0, 0.0
xs = np.linspace(X0, X0 + L, 400)
groove = 4.2 * np.exp(-((xs - 17.5) / 1.3) ** 4)
b.add_patch(Polygon(np.r_[np.c_[xs, Sy + T - groove], [[X0 + L, Sy], [X0, Sy]]], fc=PALE, ec="none"))
b.plot(xs, Sy + T - groove, color=NAVY, lw=0.8)
b.plot([X0, X0 + L], [Sy + T] * 2, color=INK, lw=0.6, ls=(0, (3, 1.6)))
b.plot([X0, X0 + L], [Sy, Sy], color=NAVY, lw=0.8)
b.plot([X0, X0], [Sy, Sy + T], color=NAVY, lw=0.8); b.plot([X0 + L, X0 + L], [Sy, Sy + T], color=NAVY, lw=0.8)
arrow(b, (21.5, Sy + T), (21.5, Sy + T - 4.2), RED, 0.6, 4, "<|-|>"); b.plot([17.5, 21.5], [Sy + T - 4.2] * 2, color=RED, lw=0.4)
b.text(22.4, Sy + T - 2.2, "depth", fontsize=6.4, color=RED, va="center")
arrow(b, (13.0, Sy), (13.0, Sy + T - 4.2), INK, 0.6, 4, "<|-|>"); b.plot([13, 17.5], [Sy + T - 4.2] * 2, color=INK, lw=0.4)
b.text(12.2, Sy + (T - 4.2) / 2, "$t_{\\min}$", fontsize=6.8, ha="right", va="center")
b.text(X0 + L + 1.5, Sy + T, "CAD", fontsize=6.4, va="center", color=INK)
b.text(X0 + L + 1.5, Sy + T - 3.6, "laser", fontsize=6.4, va="center", color=NAVY)
b.text(X0, Sy - 1.0, "section A: laser profile against CAD", fontsize=6.2, color=MUTED, va="top")
tag(fig, 0.50, 0.93, "b", "Damage geometry $g$")
fig.savefig(OUT)
