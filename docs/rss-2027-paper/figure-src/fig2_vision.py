"""Fig. 2: (a-c) station photographs from the fresh session with the current pipeline's
output; (d) contact-face IoU by material for the four training stages (labelled boxes
given, so segmentation is measured alone). Data: results/cv_versions_2026-11-26."""
import sys, os, numpy as np
REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../.."))
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from PIL import Image
from pstyle import *
apply()
OUT = sys.argv[1]
OV = REPO + "/results/cv_versions_2026-11-26/v4/overlays/"
crops = [("08_20261126_165501.jpg", (555, 390), "scratched, flagged"),
         ("18_20261126_165714.jpg", (570, 560), "translucent, missed"),
         ("20_20261126_165801.jpg", (610, 370), "translucent, false alarm")]
S = 600
fig = plt.figure(figsize=(COL, 3.05))
for i, (f, (cx, cy), cap) in enumerate(crops):
    im = Image.open(OV + f).convert("RGB")
    x0 = max(0, cx - S // 2); y0 = max(0, cy - S // 2)
    im = im.crop((x0, y0, x0 + S, y0 + S))
    ax = fig.add_axes([0.005 + i * 0.333, 0.585, 0.323, 0.355]); ax.imshow(im); ax.set_xticks([]); ax.set_yticks([])
    for sp in ax.spines.values(): sp.set_visible(True); sp.set_color(GRID); sp.set_linewidth(0.5)
    ax.text(0.0, 1.03, f"({'abc'[i]})", transform=ax.transAxes, weight="bold", va="bottom", fontsize=7.5)
    ax.text(0.15, 1.03, cap, transform=ax.transAxes, va="bottom", fontsize=6.9)
# (d) contact IoU, reference boxes, by material (SCORED.md)
mats = ["PLA", "Grey resin", "Flexible 80A", "Flexible 50A"]
iou = {"synthetic only": [0.975, 0.898, 0.975, 0.146], "+ hand-held 1": [0.979, 0.958, 0.977, 0.012],
       "+ hand-held 2": [0.981, 0.914, 0.981, 0.770], "+ station": [0.995, 0.897, 0.988, 0.895]}
ax = fig.add_axes([0.13, 0.085, 0.85, 0.33])
w = 0.19; x = np.arange(4)
for j, (k, v) in enumerate(iou.items()):
    ax.bar(x + (j - 1.5) * w, v, w * 0.92, color=VER[j], label=k, zorder=3)
ax.set_xticks(x, mats); ax.set_ylim(0, 1.05); ax.set_yticks([0, 0.5, 1.0])
ax.set_ylabel("contact-face IoU"); ax.yaxis.grid(True, color=GRID, lw=0.5, zorder=0)
ax.legend(ncol=4, loc="lower left", bbox_to_anchor=(-0.02, 0.99), handlelength=0.9, columnspacing=0.7,
          handletextpad=0.35, fontsize=6.6)
ax.text(-0.13, 1.17, "(d)", transform=ax.transAxes, weight="bold", va="bottom", fontsize=7.5)
ax.text(-0.04, 1.17, "Contact-face IoU by material and training stage", transform=ax.transAxes,
        va="bottom", fontsize=7.5)
fig.savefig(OUT, dpi=600)
