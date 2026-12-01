"""Vision results: fresh-session photographs with the final model's detection and segmentation
redrawn from the saved inspection records (results/cv_versions_2026-11-26/v4). Contact IoU by
material is in Table II; anomaly grading is in fig7_appearance.py."""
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
panels = [("08_20261126_165501", None, "scratched pad found"),
          ("18_20261126_165714", "photo_18_B01.png", "translucent, missed"),
          ("20_20261126_165801", None, "two pads, both found")]
fig = plt.figure(figsize=(COL, 1.42))
for i, (stem, ref, title) in enumerate(panels):
    im = ImageOps.exif_transpose(Image.open(RAW + stem + ".jpg")).convert("RGB")
    d = json.load(open(INS + stem + ".json"))
    if ref:
        m = np.array(Image.open(REV + ref)) > 0; ys, xs = np.nonzero(m); cx, cy = xs.mean(), ys.mean()
    else:
        b = np.array([o["detection_bbox_xyxy_px"] for o in d["objects"]]); cx, cy = (b[:, 0].min() + b[:, 2].max()) / 2, (b[:, 1].min() + b[:, 3].max()) / 2
    x0, y0 = int(cx - S / 2), int(max(0, cy - S / 2))
    ax = fig.add_axes([0.004 + i * 0.334, 0.145, 0.326, 0.326 * COL / 1.42])
    ax.imshow(np.asarray(im.crop((x0, y0, x0 + S, y0 + S)))); frame_image(ax)
    for o in d["objects"]:
        col = BLUE
        for ring in o["body"]["contours"]:
            p = np.array(ring["points_xy_px"]) - [x0, y0]
            ax.add_patch(Polygon(p, closed=True, fill=False, ec="white", lw=0.6, alpha=0.9))
        for ring in o["contact_surface"]["contours"]:
            p = np.array(ring["points_xy_px"]) - [x0, y0]
            ax.add_patch(Polygon(p, closed=True, fc=col, alpha=0.10, ec="none"))
            ax.add_patch(Polygon(p, closed=True, fill=False, ec=col, lw=0.8))
        bx0, by0, bx1, by1 = np.array(o["detection_bbox_xyxy_px"]) - [x0, y0, x0, y0]
        ax.add_patch(Rectangle((bx0, by0), bx1 - bx0, by1 - by0, fill=False, ec="#F2C14E", lw=0.7))
    if ref:
        ax.contour(m[y0:y0 + S, x0:x0 + S], levels=[0.5], colors=[GREY], linewidths=0.8, linestyles="--")
        ax.text(0.5, 0.06, "no box", transform=ax.transAxes, ha="center", fontsize=6.2, color="white",
                bbox=dict(boxstyle="round,pad=0.15", fc=MUTED, ec="none"))
    ax.set_xlim(0, S); ax.set_ylim(S, 0)
    fig.canvas.draw()
    tag(fig, 0.004 + i * 0.334, 0.94, "abc"[i], title)
# legend for the photo overlays
from matplotlib.lines import Line2D
hs = [Line2D([], [], color="#F2C14E", lw=1.0, label="detection box"), Line2D([], [], color=BLUE, lw=1.2, label="contact face"),
      Line2D([], [], color=GREY, lw=1.0, ls="--", label="labelled pad, missed")]
fig.legend(handles=hs, loc="center", bbox_to_anchor=(0.5, 0.06), ncol=3, fontsize=6.6, handlelength=1.6, columnspacing=1.2)
fig.savefig(OUT)
