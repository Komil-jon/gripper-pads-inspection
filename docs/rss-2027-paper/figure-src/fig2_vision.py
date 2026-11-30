"""Fig. 2: (a-c) fresh-session photographs with the final round's output redrawn from the saved
inspection records; (d) contact-face IoU by material for the four training rounds (labelled boxes
given, so segmentation is measured alone). Data: results/cv_versions_2026-11-26."""
import sys, os, json, numpy as np
REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../.."))
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon, Rectangle
from PIL import Image, ImageOps
from pstyle import *
apply()
OUT = sys.argv[1]
RAW = REPO + "/data/field_tests/2026-11-26_cv_raw/"
INS = REPO + "/results/cv_versions_2026-11-26/v4/inspections/"
REV = REPO + "/data/field_tests/2026-11-26_cv_reviewed/target_instances/"
S = 1250
panels = [("08_20261126_165501", None, "scratched"),
          ("18_20261126_165714", "photo_18_B01.png", "translucent, missed"),
          ("20_20261126_165801", None, "intact, flagged")]
fig = plt.figure(figsize=(COL, 3.15))
for i, (stem, ref, title) in enumerate(panels):
    im = ImageOps.exif_transpose(Image.open(RAW + stem + ".jpg")).convert("RGB")
    d = json.load(open(INS + stem + ".json"))
    if ref:
        m = np.array(Image.open(REV + ref)) > 0; ys, xs = np.nonzero(m); cx, cy = xs.mean(), ys.mean()
    else:
        b = np.array([o["detection_bbox_xyxy_px"] for o in d["objects"]]); cx, cy = (b[:, 0].min() + b[:, 2].max()) / 2, (b[:, 1].min() + b[:, 3].max()) / 2
    x0, y0 = int(cx - S / 2), int(max(0, cy - S / 2))
    ax = fig.add_axes([0.004 + i * 0.334, 0.555, 0.326, 0.37])
    ax.imshow(np.asarray(im.crop((x0, y0, x0 + S, y0 + S)))); frame_image(ax)
    for o in d["objects"]:
        flagged = o["surface_damage"]["status"] == "flagged"
        col = RED if flagged else GREEN
        for ring in o["body"]["contours"]:
            p = np.array(ring["points_xy_px"]) - [x0, y0]
            ax.add_patch(Polygon(p, closed=True, fill=False, ec="white", lw=0.6, alpha=0.9))
        for ring in o["contact_surface"]["contours"]:
            p = np.array(ring["points_xy_px"]) - [x0, y0]
            ax.add_patch(Polygon(p, closed=True, fc=col, alpha=0.10, ec="none"))
            ax.add_patch(Polygon(p, closed=True, fill=False, ec=col, lw=0.8))
        bx0, by0, bx1, by1 = np.array(o["detection_bbox_xyxy_px"]) - [x0, y0, x0, y0]
        ax.text(bx0, by0 - 18, f"{o['surface_damage']['score']:.2f}", color="white", fontsize=5.8, va="bottom",
                bbox=dict(boxstyle="round,pad=0.15", fc=col, ec="none"))
    if ref:
        ax.contour(m[y0:y0 + S, x0:x0 + S], levels=[0.5], colors=[GREY], linewidths=0.8, linestyles="--")
        ax.text(0.5, 0.06, "no box", transform=ax.transAxes, ha="center", fontsize=6.2, color="white",
                bbox=dict(boxstyle="round,pad=0.15", fc=MUTED, ec="none"))
    ax.set_xlim(0, S); ax.set_ylim(S, 0)
    fig.canvas.draw()
    tag(fig, 0.004 + i * 0.334, 0.945, "abc"[i], title)
# legend for the photo overlays
from matplotlib.lines import Line2D
hs = [Line2D([], [], color=GREEN, lw=1.2, label="contact face, passed"), Line2D([], [], color=RED, lw=1.2, label="contact face, flagged"),
      Line2D([], [], color=GREY, lw=1.0, ls="--", label="labelled pad, missed")]
fig.legend(handles=hs, loc="center", bbox_to_anchor=(0.5, 0.512), ncol=3, fontsize=6.6, handlelength=1.6, columnspacing=1.2)
# (d)
mats = ["PLA", "Grey resin", "Flexible 80A", "Flexible 50A"]
iou = [[0.975, 0.898, 0.975, 0.146], [0.979, 0.958, 0.977, 0.012], [0.981, 0.914, 0.981, 0.770], [0.995, 0.897, 0.988, 0.895]]
ax = fig.add_axes([0.125, 0.085, 0.865, 0.30])
w = 0.19; x = np.arange(4)
for j, v in enumerate(iou):
    ax.bar(x + (j - 1.5) * w, v, w * 0.9, color=ROUNDS[j], label=ROUND_NAMES[j], zorder=3)
ax.set_xticks(x, mats); ax.set_ylim(0, 1.0); ax.set_yticks([0, 0.5, 1.0]); ax.set_xlim(-0.5, 3.5)
ax.set_ylabel("contact IoU"); ax.yaxis.grid(True, color=GRID, lw=0.5, zorder=0); ax.tick_params(axis="x", length=0)
ax.legend(ncol=4, loc="lower left", bbox_to_anchor=(-0.01, 1.0), handlelength=0.9, columnspacing=0.8, fontsize=6.6)
tag(fig, 0.004, 0.445, "d", "Contact-face IoU by material, four training rounds")
fig.savefig(OUT)
