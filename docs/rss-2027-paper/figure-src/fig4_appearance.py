"""Fig. 4: limits of appearance. (a-c) the faintly scratched Flexible 80A pad of the fresh
session: whole contact face, a 200-px window at the photo's resolution, and the same window
at the 256-px resolution at which PatchCore scores the face (crop with 15 % margin, then
letterbox, as in src/gripper_cv/anomaly.py). (d) v3 PatchCore scores by material in two
station sessions; no face was in the v3 memory bank."""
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

fig = plt.figure(figsize=(COL, 3.25))
ax = fig.add_axes([0.0, 0.565, 0.215, 0.39]); ax.imshow(crop); ax.axis("off")
ax.add_patch(Rectangle((wx, wy), ws, ws, fill=False, ec=RED, lw=0.8))
ax.text(0.0, 1.02, "(a)", transform=ax.transAxes, weight="bold", fontsize=7.5, va="bottom")
ax.text(0.27, 1.02, "face", transform=ax.transAxes, fontsize=7.2, va="bottom")
for k, (img, cap) in enumerate([(full_win, "window, photo pixels"), (scored_win, "window, as scored (256 px)")]):
    a = fig.add_axes([0.235 + k * 0.385, 0.565, 0.37, 0.39]); a.imshow(img); a.set_xticks([]); a.set_yticks([])
    for sp in a.spines.values(): sp.set_visible(True); sp.set_color(RED); sp.set_linewidth(0.8)
    a.text(0.0, 1.02, "(%s)" % "bc"[k], transform=a.transAxes, weight="bold", fontsize=7.5, va="bottom")
    a.text(0.11, 1.02, cap, transform=a.transAxes, fontsize=7.2, va="bottom")

# (d) scores by material, two sessions, v3 (threshold = max held-out intact score)
TH = 2.868
mats = ["PLA", "Grey resin", "Flexible 80A", "Flexible 50A"]
s1 = json.load(open(REPO + "/results/patchcore_comparison/scores_35cm_all_versions.json"))["surfaces"]
S1 = [("Flexible 80A" if s["material"].startswith("Flexible 80A") else s["material"], s["condition"] == "damaged", s["v3"]) for s in s1]
S2 = []
code = {"P": "PLA", "G": "Grey resin", "A": "Flexible 80A", "B": "Flexible 50A"}
for row in csv.DictReader(open(REPO + "/results/cv_versions_2026-11-26/per_photo.csv")):
    if row["version"] != "v3" or not row["damage_score"]: continue
    pads = re.findall(r"\b([PGAB]\d\d)\b", row["content"])
    for p, sc in zip(pads, row["damage_score"].split(";")):
        if sc: S2.append((code[p[0]], "scratched" in row["content"] and p[0] == "A" and int(p[1:]) <= 3, float(sc)))
rng = np.random.default_rng(1)
axes = [fig.add_axes([0.13, 0.10, 0.415, 0.34]), fig.add_axes([0.575, 0.10, 0.415, 0.34])]
for a, S, title in zip(axes, [S1, S2], ["session 1 (reviewed masks)", "session 2 (pipeline masks)"]):
    a.axhspan(TH, 3.4, color="#FBEDEC", lw=0, zorder=0); a.axhline(TH, color=INK, lw=0.7, ls="--", zorder=1)
    for mat, dmg, sc in S:
        i = mats.index(mat) + rng.uniform(-0.2, 0.2)
        if dmg: a.scatter(i, sc, marker="D", s=14, color=RED, edgecolor="white", lw=0.4, zorder=4)
        else: a.scatter(i, sc, s=9, color=GREY, edgecolor="white", lw=0.3, zorder=3)
    a.set_xticks(range(4), ["PLA", "resin", "80A", "50A"]); a.set_xlim(-0.55, 3.55); a.set_ylim(2.0, 3.35)
    a.set_title(title, fontsize=7.2, pad=2)
    n_i = sum(1 for _, d, _ in S if not d); f_i = sum(1 for _, d, s in S if not d and s > TH)
    n_d = sum(1 for _, d, _ in S if d); f_d = sum(1 for _, d, s in S if d and s > TH)
    a.text(0.03, 0.97, f"scratched {f_d}/{n_d} flagged\nintact {f_i}/{n_i} flagged", transform=a.transAxes,
           fontsize=6.4, va="top", linespacing=1.0)
axes[0].set_ylabel("anomaly score $s_a$"); axes[1].set_yticklabels([])
axes[0].text(-0.25, 1.12, "(d)", transform=axes[0].transAxes, weight="bold", fontsize=7.5, va="bottom")
axes[0].text(-0.06, 1.12, "Scores by material; dashed: threshold", transform=axes[0].transAxes, fontsize=7.2, va="bottom")
axes[1].scatter([], [], marker="D", s=14, color=RED, label="scratched"); axes[1].scatter([], [], s=9, color=GREY, label="intact")
axes[1].legend(loc="lower right", fontsize=6.4, handletextpad=0.1, borderaxespad=0.1)
fig.savefig(OUT, dpi=600)
print(len(S1), len(S2), r, crop.size)
