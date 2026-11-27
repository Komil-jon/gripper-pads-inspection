"""Build report figures. Figures are drawn at their final printed width so
font sizes in points are the printed sizes (minimum 10 pt)."""
import json, sys
from pathlib import Path
import numpy as np
from PIL import Image
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch, Rectangle, Polygon

REPO = Path(sys.argv[1])
OUT = Path(sys.argv[2]); OUT.mkdir(exist_ok=True)
DRAFT_MEDIA = Path(sys.argv[3])
sys.path.insert(0, str(Path(__file__).resolve().parent))
from figstyle import apply as _apply, ax_title, INK

plt.rcParams.update({"font.family": "Arial", "font.size": 10, "axes.titlesize": 11,
                     "axes.labelsize": 10, "xtick.labelsize": 10, "ytick.labelsize": 10,
                     "legend.fontsize": 10, "savefig.dpi": 300})
NAVY = "#0F4761"; BLUE = "#2D6FA3"; ORANGE = "#C2671C"; GREY = "#6B6B6B"; LIGHT = "#EAF1F6"
CM = 1 / 2.54
_apply()

# ---------------- Figure 1: system diagram ----------------
def box(ax, x, y, w, h, title, body="", dashed=False, fc="white"):
    p = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.08",
                       lw=1.3, ec=NAVY, fc=fc, ls=(0, (4, 2.5)) if dashed else "-")
    ax.add_patch(p)
    ax.text(x + w / 2, y + h - 0.2, title, ha="center", va="top", fontsize=10, weight="bold", color=NAVY)
    if body:
        ax.text(x + w / 2, y + h - 0.55, body, ha="center", va="top", fontsize=10, color="#222", linespacing=1.15)
    return (x, y, w, h)

def arrow(ax, p0, p1, color, label=None, lpos=0.5, loff=(0, 0.12), style="-|>", ls="-", ha="center", rad=0.0, z=3):
    a = FancyArrowPatch(p0, p1, arrowstyle=style, mutation_scale=11, lw=1.5, color=color, ls=ls,
                        connectionstyle=f"arc3,rad={rad}", shrinkA=2, shrinkB=2, zorder=z)
    ax.add_patch(a)
    if label:
        mx = p0[0] + (p1[0] - p0[0]) * lpos + loff[0]; my = p0[1] + (p1[1] - p0[1]) * lpos + loff[1]
        ax.text(mx, my, label, fontsize=10, color=color, ha=ha, va="bottom",
                bbox=dict(fc="white", ec="none", pad=0.6))

fig = plt.figure(figsize=(16 * CM, 11.9 * CM))
ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, 16); ax.set_ylim(0, 11.9); ax.axis("off")
ax.add_patch(Rectangle((3.0, 0.75), 10.1, 10.45, fill=False, ec=GREY, lw=1.0, ls=(0, (1, 2))))
ax.text(3.15, 11.05, "Inspection station", fontsize=10, color=GREY, va="top")
ax.text(1.3, 11.6, "Inputs", fontsize=11, weight="bold", color=NAVY, ha="center", va="top")
ax.text(14.6, 11.6, "Outputs", fontsize=11, weight="bold", color=NAVY, ha="center", va="top")
# inputs
box(ax, 0.1, 8.6, 2.4, 2.0, "Gripper pad", "PLA, resin or\nFlexible 50A")
box(ax, 0.1, 6.5, 2.4, 1.85, "Records", "CAD, material,\nprint settings")
box(ax, 0.1, 3.5, 2.4, 1.85, "Operator", "commands,\ncalibration")
box(ax, 0.1, 1.05, 2.4, 1.85, "Mains", "motor and\nscanner PSUs")
# station
box(ax, 3.3, 8.6, 2.5, 2.0, "Camera", "fixed,\noverhead RGB")
box(ax, 3.3, 5.1, 2.5, 1.9, "Arduino Uno", "bounded\npulse moves")
box(ax, 3.3, 1.05, 2.5, 1.85, "Stepper", "TB6600 driver\n+ motor")
box(ax, 6.7, 4.0, 2.85, 6.6, "Laptop", "Studio software\n\nYOLO11n detect\nU-Net segment\nPatchCore score\n\nmotion planning\nscan analysis\nrun records")
box(ax, 6.7, 1.05, 2.85, 1.85, "Conveyor belt", "stop line, then\n5 mm/s scan")
box(ax, 10.25, 8.6, 2.5, 2.0, "Laser", "scanCONTROL\n2700/100", dashed=True)
box(ax, 10.4, 5.2, 2.3, 2.0, "Metrology", "scan vs CAD,\ncrack map", dashed=True)
box(ax, 10.4, 1.05, 2.3, 2.6, "Capacity", "FEA on CAD\n+ measured\ndamage", dashed=True)
# outputs
box(ax, 13.35, 7.0, 2.55, 2.0, "Location", "box, contact\nmask, score", fc=LIGHT)
box(ax, 13.35, 4.1, 2.55, 2.0, "Damage", "crack density,\ndepth, shape", dashed=True, fc=LIGHT)
box(ax, 13.35, 1.05, 2.55, 2.0, "Condition", "rating and\nload capacity", dashed=True, fc=LIGHT)
# data
arrow(ax, (2.5, 9.6), (3.3, 9.6), BLUE)
arrow(ax, (5.8, 9.6), (6.7, 9.6), BLUE, "RGB", lpos=0.5, loff=(0, 0.08))
arrow(ax, (10.25, 9.6), (9.55, 9.6), BLUE, ls="--")
arrow(ax, (2.5, 7.8), (6.7, 7.8), BLUE)
arrow(ax, (9.55, 6.2), (10.4, 6.2), BLUE, ls="--")
arrow(ax, (11.55, 5.2), (11.55, 3.65), BLUE, ls="--")
arrow(ax, (9.55, 8.0), (13.35, 8.0), BLUE, "inspection JSON", lpos=0.62, loff=(0, 0.08))
arrow(ax, (12.7, 5.7), (13.35, 5.4), BLUE, ls="--")
arrow(ax, (14.625, 4.1), (14.625, 3.05), BLUE, ls="--")
arrow(ax, (12.7, 2.1), (13.35, 2.1), BLUE, ls="--")
arrow(ax, (5.8, 5.55), (6.7, 5.55), BLUE)
# control
ax.plot([2.6, 6.6], [4.45, 4.45], color="white", lw=6, zorder=2.5)
arrow(ax, (2.5, 4.45), (6.7, 4.45), ORANGE)
arrow(ax, (6.7, 6.55), (5.8, 6.55), ORANGE, "USB", lpos=0.5, loff=(0, 0.08))
arrow(ax, (4.55, 5.1), (4.55, 2.9), ORANGE, "STEP/DIR", lpos=0.85, loff=(0.12, -0.1), ha="left", z=2)
arrow(ax, (5.8, 1.97), (6.7, 1.97), ORANGE)
# power
arrow(ax, (2.5, 2.3), (3.3, 2.3), GREY, "12 V", lpos=0.5, loff=(0, 0.06))
ax.plot([1.3, 1.3, 12.92, 12.92], [1.05, 0.45, 0.45, 9.1], color=GREY, lw=1.5)
arrow(ax, (12.92, 9.1), (12.75, 9.1), GREY)
# legend
for i, (c, ls, t) in enumerate([(BLUE, "-", "data"), (ORANGE, "-", "control"), (GREY, "-", "power"), (NAVY, (0, (4, 2.5)), "dashed: semester 2")]):
    x0 = 3.2 + i * 2.2
    ax.plot([x0, x0 + 0.55], [0.12, 0.12], color=c, lw=1.6, ls=ls)
    ax.text(x0 + 0.65, 0.12, t, fontsize=10, va="center")
fig.savefig(OUT / "fig1_system.png"); plt.close(fig)

# ---------------- Figure 2: V12 CAD ----------------
fig, axs = plt.subplots(1, 2, figsize=(15 * CM, 7.4 * CM))
for a, f, t in zip(axs, ["V12_ASSEMBLY.png", "V12_FLUSH_COLUMN_JOINT.png"],
                   ["(a) Full gantry assembly", "(b) Column-to-stand joint"]):
    im = Image.open(REPO / "hardware/gantry_station_v12/03_REFERENCE" / f).convert("RGB")
    arr = np.asarray(im); mask = (arr < 240).any(axis=2); ys, xs = np.where(mask)
    pad = 30
    im = im.crop((max(xs.min() - pad, 0), max(ys.min() - pad, 0), min(xs.max() + pad, im.width), min(ys.max() + pad, im.height)))
    a.imshow(im); a.set_title(t, loc="left"); a.axis("off")
fig.tight_layout(); fig.savefig(OUT / "fig2_cad.png"); plt.close(fig)

# ---------------- Figure 3: label review real_0047 ----------------
img = np.asarray(Image.open(REPO / "data/real_v1_reviewed/images/real_0047.jpg").convert("RGB")).astype(float) / 255
def overlay(mask_path):
    m = np.asarray(Image.open(mask_path)); m = (m > 0) if m.ndim == 2 else (m[..., :3].sum(-1) > 0)
    if m.shape != img.shape[:2]:
        m = np.asarray(Image.fromarray(m.astype(np.uint8) * 255).resize((img.shape[1], img.shape[0]), Image.NEAREST)) > 0
    out = img.copy(); col = np.array([0.89, 0.45, 0.10])
    out[m] = out[m] * 0.45 + col * 0.55
    return out, m
draft, md = overlay(REPO / "data/annotation_history/real_v1_draft/contact_instances/real_0047.png")
rev, mr = overlay(REPO / "data/real_v1_reviewed/contact_instances/real_0047.png")
u = md | mr; ys, xs = np.where(u); m_ = 120
y0, y1 = max(ys.min() - m_, 0), min(ys.max() + m_, img.shape[0]); x0, x1 = max(xs.min() - m_, 0), min(xs.max() + m_, img.shape[1])
draft = draft[y0:y1, x0:x1]; rev = rev[y0:y1, x0:x1]
fig, axs = plt.subplots(1, 2, figsize=(15 * CM, 15 * CM * (y1 - y0) / (2 * (x1 - x0)) + 1.0 * CM))
for a, im_, t in zip(axs, [draft, rev], ["(a) AI-assisted draft label", "(b) After my manual review"]):
    a.imshow(im_); a.set_title(t, loc="left"); a.axis("off")
fig.tight_layout(); fig.savefig(OUT / "fig3_labels.png"); plt.close(fig)

# ---------------- Figure 4: scan sequence schematic ----------------
fig = plt.figure(figsize=(16 * CM, 5.6 * CM))
ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, 16); ax.set_ylim(0, 5.6); ax.axis("off")
ax.add_patch(Rectangle((0.3, 1.0), 15.4, 0.35, fc="#D9D9D9", ec=GREY))
ax.text(0.35, 0.55, "belt travel  →", fontsize=10, color=GREY)
# camera
ax.add_patch(Polygon([[2.6, 4.9], [3.4, 4.9], [3.0, 4.4]], fc=NAVY))
ax.plot([3.0, 1.6], [4.4, 1.35], color=BLUE, lw=0.8, ls="--"); ax.plot([3.0, 4.4], [4.4, 1.35], color=BLUE, lw=0.8, ls="--")
ax.text(3.0, 5.05, "camera", ha="center", fontsize=10)
ax.add_patch(Rectangle((2.3, 1.35), 1.0, 0.45, fc=ORANGE, ec="k", lw=0.6))
ax.text(2.8, 2.0, "pad detected", ha="center", fontsize=10)
# stop line
ax.plot([6.4, 6.4], [0.9, 3.4], color="k", lw=1.2, ls="-.")
ax.text(6.4, 3.5, "stop line", ha="center", fontsize=10)
ax.add_patch(Rectangle((5.35, 1.35), 1.0, 0.45, fc=ORANGE, ec="k", lw=0.6, alpha=0.6))
# zones
ax.annotate("", xy=(6.4, 2.65), xytext=(8.9, 2.65), arrowprops=dict(arrowstyle="<->", color=GREY))
ax.text(7.65, 2.2, "run-in v²/2a", ha="center", fontsize=10, color=GREY)
ax.annotate("", xy=(9.0, 2.65), xytext=(15.2, 2.65), arrowprops=dict(arrowstyle="<->", color=ORANGE))
ax.text(13.6, 2.75, "constant v:\nprofiles recorded", ha="center", fontsize=10, color=ORANGE)
# laser
ax.add_patch(Rectangle((10.9, 4.45), 1.4, 0.6, fc=NAVY))
ax.text(11.6, 5.12, "laser profiler", ha="center", fontsize=10)
ax.add_patch(Polygon([[11.6, 4.45], [11.2, 1.35], [12.0, 1.35]], fc="#E53935", alpha=0.25))
ax.plot([11.6, 11.6], [4.45, 1.35], color="#E53935", lw=1.2)
for k in range(8):
    x = 9.3 + k * 0.6
    ax.plot([x, x], [1.38, 1.75], color="#E53935", lw=0.8)
ax.annotate("Δy = v/f", xy=(9.9, 1.6), xytext=(8.6, 0.45), fontsize=10, arrowprops=dict(arrowstyle="-", color=GREY))
ax.annotate("", xy=(3.0, 4.15), xytext=(11.6, 4.15), arrowprops=dict(arrowstyle="<->", color=GREY))
ax.text(7.3, 4.25, "camera-to-laser offset (calibrated)", ha="center", fontsize=10, color=GREY)
fig.savefig(OUT / "fig4_scan.png"); plt.close(fig)

# ---------------- Figure 5: vision comparison ----------------
rows = json.load(open(REPO / "results/v3/comparison_v3.json"))
def get(ts, ex, key):
    for r in rows:
        if r["test_set"] == ts and r["experiment"] == ex and r["mode"] == "detected_boxes":
            return r[key]
models = [("reviewed_v2", "Earlier model", "#9A9A9A"), ("v3", "Current model", BLUE)]
fig, axs = plt.subplots(1, 2, figsize=(15 * CM, 7.0 * CM))
for a, key, title, sc, fmt, yl in zip(axs, ["recall", "contact_IoU"], ["(a) Pad recall", "(b) Contact-face IoU"],
                                  [100, 1], ["{:.1f}", "{:.3f}"], ["Recall (%)", "Mean IoU"]):
    x = np.arange(2)
    for i, (ex, lab, c) in enumerate(models):
        vals = [get(ts, ex, key) * sc for ts in ["test_real", "test_real_v2"]]
        a.bar(x + (i - 0.5) * 0.36, vals, 0.34, color=c, label=lab)
        for xi, v in zip(x + (i - 0.5) * 0.36, vals):
            a.text(xi, v + 0.02 * sc, fmt.format(v), ha="center", fontsize=10)
    a.set_xticks(x, ["Batch 1\n(17 images)", "Batch 2\n(21 images)"])
    a.set_ylim(0, 1.12 * sc); a.set_ylabel(yl); ax_title(a, title[1], title[4:])
    a.spines[["top", "right"]].set_visible(False)
fig.legend(*axs[0].get_legend_handles_labels(), frameon=False, loc="upper center", ncol=2, bbox_to_anchor=(0.5, 1.0))
fig.tight_layout(rect=(0, 0, 1, 0.9)); fig.savefig(OUT / "fig5_vision.png"); plt.close(fig)

# ---------------- Figure 6: PatchCore undamaged scores ----------------
g1 = json.load(open(REPO / "results/damage_20261104/good_test_real.json"))
g2 = json.load(open(REPO / "results/damage_20261104/good_test_real_v2.json"))
thr = g1["threshold"]
fig = plt.figure(figsize=(15 * CM, 7.0 * CM))
a0 = fig.add_axes([0.0, 0.03, 0.36, 0.8])
fa = [r for r in g2["rows"] if r["score"] > thr][0]
src = Image.open(REPO / "data/real_v2_reviewed" / fa["image"]).convert("RGB")
mk = np.asarray(Image.open(REPO / "data/real_v2_reviewed/target_instances" / (Path(fa["image"]).stem + ".png")))
mk = mk[..., 0] if mk.ndim == 3 else mk
mk = np.asarray(Image.fromarray(mk).resize(src.size, Image.NEAREST)) == fa["instance_id"]
ys, xs = np.where(mk); cx, cy = (xs.min() + xs.max()) // 2, (ys.min() + ys.max()) // 2
hw = int(max(xs.max() - xs.min(), ys.max() - ys.min()) * 0.62)
a0.imshow(src.crop((cx - hw, cy - hw, cx + hw, cy + hw))); a0.axis("off"); ax_title(a0, "a", "False alarm: Flexible 50A")
a1 = fig.add_axes([0.50, 0.2, 0.48, 0.66])
rng = np.random.default_rng(3)
for i, (g, c) in enumerate([(g1, "#9A9A9A"), (g2, BLUE)]):
    s = np.array([r["score"] for r in g["rows"]])
    xs = i + rng.uniform(-0.18, 0.18, len(s))
    over = s > thr
    a1.scatter(xs[~over], s[~over], s=22, color=c, edgecolor="white", lw=0.5)
    a1.scatter(xs[over], s[over], s=46, color="#C62828", edgecolor="white", lw=0.5, zorder=3)
a1.axhline(thr, color="k", ls="--", lw=1)
a1.text(-0.45, thr + 0.025, f"threshold {thr:.3f}", fontsize=10)
a1.set_xticks([0, 1], [f"Batch 1\n({g1['surfaces']} surfaces)", f"Batch 2\n({g2['surfaces']} surfaces)"])
a1.set_xlim(-0.5, 1.5); a1.set_ylabel("Anomaly score"); ax_title(a1, "b", "Undamaged test surfaces")
a1.spines[["top", "right"]].set_visible(False)
fig.savefig(OUT / "fig6_patchcore.png"); plt.close(fig)
print("done")
