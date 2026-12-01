"""Specimens and the damage studied: (a) one intact pad of each material, (b) the three
hand-scratched Flexible 80A pads and a close-up of one contact face. All crops come from the
26 Nov station session (12 MP overhead photographs at 35 cm); pads are cropped around their
labelled outline. Data: data/field_tests/2026-11-26_cv_reviewed."""
import sys, os, numpy as np
REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../.."))
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from PIL import Image, ImageOps
from pstyle import *
apply()
OUT = sys.argv[1]
D = REPO + "/data/field_tests/2026-11-26_cv_reviewed/"

def load(stem):
    im = ImageOps.exif_transpose(Image.open(D + "images/" + stem + ".jpg")).convert("RGB")
    m = np.array(Image.open(D + "target_instances/" + stem + ".png")) > 0
    return im, m

def square(im, m, margin=0.22, asp=0.82):
    ys, xs = np.nonzero(m); cx, cy = (xs.min() + xs.max()) / 2, (ys.min() + ys.max()) / 2
    h = max(xs.max() - xs.min(), ys.max() - ys.min()) * (0.5 + margin)
    box = (int(cx - h), int(cy - h * asp), int(cx + h), int(cy + h * asp))
    return im.crop(box), box

fig = plt.figure(figsize=(COL, 1.72))
n, gap, x0 = 4, 0.012, 0.0
w = (1 - (n - 1) * gap) / n
hh = w * COL / 1.72 * 0.82              # panels 1 : 0.82 in figure coordinates
rows = [0.492, 0.012]
intact = [("photo_01_P02", "PLA"), ("photo_05_G05", "grey resin"), ("photo_11_A04", "Flexible 80A"),
          ("photo_15_B06", "Flexible 50A")]
for i, (stem, name) in enumerate(intact):
    im, m = load(stem); c, _ = square(im, m)
    ax = fig.add_axes([x0 + i * (w + gap), rows[0], w, hh]); ax.imshow(c); frame_image(ax)
    ax.text(0.04, 0.04, name, transform=ax.transAxes, fontsize=6.6, color="white", va="bottom",
            bbox=dict(boxstyle="round,pad=0.15", fc=NAVY, ec="none", alpha=0.85))
tag(fig, 0.0, rows[0] + hh + 0.022, "a", "Intact specimens, one per material (different designs)")

scratched = ["photo_09_A02", "photo_08_A01", "photo_10_A03"]
for i, stem in enumerate(scratched):
    im, m = load(stem); c, box = square(im, m, 0.12)
    ax = fig.add_axes([x0 + i * (w + gap), rows[1], w, hh]); ax.imshow(c); frame_image(ax, RED, 0.8)
    if i == 0:
        # close-up window on the scratched face, shown at photo resolution with a contrast stretch
        ys, xs = np.nonzero(m); cx, cy = int(xs.mean()), int(ys.mean()); s = int(0.30 * (box[2] - box[0]))
        win = (cx - s // 2, cy - int(s * 0.41), cx + s // 2, cy + int(s * 0.41))
        z = ImageOps.autocontrast(im.crop(win).convert("L"), cutoff=1).convert("RGB")
        ax.add_patch(Rectangle((win[0] - box[0], win[1] - box[1]), win[2] - win[0], win[3] - win[1], fill=False, ec="white", lw=0.8))
        zx = fig.add_axes([x0 + 3 * (w + gap), rows[1], w, hh]); zx.imshow(z); frame_image(zx, RED, 0.8)
        zx.text(0.04, 0.04, "close-up", transform=zx.transAxes, fontsize=6.6, color="white", va="bottom",
                bbox=dict(boxstyle="round,pad=0.15", fc=RED, ec="none", alpha=0.85))
tag(fig, 0.0, rows[1] + hh + 0.022, "b", "Hand-scratched Flexible 80A pads and a close-up")
fig.savefig(OUT)
