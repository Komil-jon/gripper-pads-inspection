"""Fig. 4: limits of appearance. (a-c) the faintly scratched Flexible 80A pad of the fresh
session: whole contact face, a 200-px window at the photo's resolution, and the same window
at the 256-px resolution at which PatchCore scores the face (crop with 15 % margin, then
letterbox, as in src/gripper_cv/anomaly.py). (d) scores of the same session's 22 reviewed faces from
the final memory bank (batches 1-3; no test photo in it) with its pass / check / damaged bands;
(e) AUROC against input size for three memory banks (results/patchcore_comparison)."""
import sys, os, json, csv, re, numpy as np
REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../.."))
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from PIL import Image, ImageOps
from pstyle import *
apply()
OUT = sys.argv[1]
FT = REPO + "/data/field_tests/"
im = ImageOps.exif_transpose(Image.open(FT + "2026-11-26_cv_raw/10_20261126_165513.jpg")).convert("RGB")
m = np.array(Image.open(FT + "2026-11-26_cv_reviewed/contact_instances/photo_10_A03.png")) > 0
ys, xs = np.nonzero(m); x1, y1, x2, y2 = xs.min(), ys.min(), xs.max() + 1, ys.max() + 1
dx, dy = (x2 - x1) * 0.15, (y2 - y1) * 0.15
bx = (int(x1 - dx), int(y1 - dy), int(np.ceil(x2 + dx)), int(np.ceil(y2 + dy)))
crop = im.crop(bx); r = 256 / max(crop.size)
scored = crop.resize((round(crop.width * r), round(crop.height * r)), Image.Resampling.BILINEAR)
# window in crop coordinates
wx, wy, ws = int(dx) + 90, int(dy) + 150, 200
full_win = crop.crop((wx, wy, wx + ws, wy + ws))
sw = scored.crop((round(wx * r), round(wy * r), round((wx + ws) * r), round((wy + ws) * r)))
scored_win = sw.resize((ws, ws), Image.Resampling.NEAREST)

fig = plt.figure(figsize=(COL, 2.65))
ax = fig.add_axes([0.0, 0.535, 0.215, 0.42]); ax.imshow(crop); frame_image(ax, "white")
ax.add_patch(Rectangle((wx, wy), ws, ws, fill=False, ec=NAVY, lw=0.9))
tag(fig, 0.0, 0.968, "a", "face")
for k, (img, cap) in enumerate([(full_win, "photo pixels"), (scored_win, "as scored, 256 px")]):
    a = fig.add_axes([0.235 + k * 0.385, 0.535, 0.37, 0.42]); a.imshow(img); frame_image(a, NAVY, 0.9)
    tag(fig, 0.235 + k * 0.385, 0.968, "bc"[k], cap)
# (d) scores by material, 26 Nov session, final memory bank (batches 1-3, 256 px), reviewed faces.
# Bands from the bank's own 55 held-out intact faces: damaged > maximum, check > 75th percentile.
D = json.load(open(REPO + "/results/patchcore_comparison/scores_station_2026-11-26_b123.json"))
DMG, CHK = D["damaged_limit"], D["check_limit"]
mats = ["PLA", "Grey resin", "Flexible 80A", "Flexible 50A"]
a = fig.add_axes([0.13, 0.12, 0.47, 0.30])
lo, hi = 1.7, 3.3
a.axhspan(DMG, hi, color=RED_T, lw=0, zorder=0); a.axhspan(CHK, DMG, color=AMBER_T, lw=0, zorder=0)
a.axhspan(lo, CHK, color=GREEN_T, lw=0, zorder=0)
for y in (DMG, CHK): a.axhline(y, color=INK, lw=0.5, ls="--", zorder=1)
rng = np.random.default_rng(3)
for r in D["surfaces"]:
    i = mats.index(r["material"]) + rng.uniform(-0.2, 0.2)
    if r["condition"] == "damaged": a.scatter(i, r["score"], marker="D", s=14, color=RED, edgecolor="white", lw=0.4, zorder=4)
    else: a.scatter(i, r["score"], s=9, color=GREY, edgecolor="white", lw=0.3, zorder=3)
for y, t, c in [((DMG + hi) / 2, "damaged", RED), ((CHK + DMG) / 2, "check", AMBER), ((lo + CHK) / 2 - 0.25, "pass", GREEN)]:
    a.text(-0.5, y, t, fontsize=6.4, color=c, va="center", weight="bold")
a.set_xticks(range(4), ["PLA", "resin", "80A", "50A"]); a.set_xlim(-0.55, 3.55); a.set_ylim(lo, hi)
a.set_ylabel("anomaly score $s_a$")
a.scatter([], [], marker="D", s=14, color=RED, label="scratched"); a.scatter([], [], s=9, color=GREY, label="intact")
a.legend(loc="lower right", fontsize=6.4, handletextpad=0.1, borderaxespad=0.1)
tag(fig, 0.0, 0.452, "d", "Score bands, 22 faces")
# (e) ranking quality against PatchCore input size, three memory banks (12 models)
rows = []
for line in open(REPO + "/results/patchcore_comparison/resolution_comparison.md"):
    m_ = re.match(r"\|\s*batches ([\d+]+)\s*\|\s*(\d+)\s*\|\s*([\d.]+)\s*\|\s*([\d.]+)", line)
    if m_: rows.append((m_[1], int(m_[2]), float(m_[3]), float(m_[4])))
e = fig.add_axes([0.725, 0.12, 0.27, 0.30])
for k, (bank, col) in enumerate([("1+2", ROUNDS[1]), ("1+2+3", ROUNDS[3]), ("2+3", ROUNDS[2])]):
    r = sorted([x for x in rows if x[0] == bank], key=lambda x: x[1])
    e.plot([x[1] for x in r], [x[2] for x in r], "-o", ms=2.6, lw=0.9, color=col, label=f"bank {bank}")
    e.plot([x[1] for x in r], [x[3] for x in r], ":", lw=0.8, color=col)
e.text(200, 1.005, "without 50A", fontsize=6.2, color=MUTED, va="bottom")
e.text(200, 0.725, "all faces", fontsize=6.2, color=MUTED, va="bottom")
e.set_xticks([192, 256, 384, 512]); e.set_xlim(170, 535); e.set_ylim(0.7, 1.06); e.set_yticks([0.7, 0.8, 0.9, 1.0])
e.set_xlabel("input size (px)", labelpad=1); e.set_ylabel("AUROC", labelpad=1)
e.tick_params(axis="x", labelsize=6.2)
tag(fig, 0.63, 0.452, "e", "AUROC vs. input size")
fig.savefig(OUT, dpi=600)
print(len(D["surfaces"]), DMG, CHK, rows)
