"""Figure 5 (station calibration) and Figure 6 (conveyor field test, 35 cm, input 768)."""
import sys, os, json, csv, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from PIL import Image
from figstyle import apply, INK, MUTED, NAVY, BLUE, RED, CM, ax_title
apply()
REPO, OUTDIR = sys.argv[1], sys.argv[2]
GREY = "#9AA1A8"

# ---------------- Figure 5: calibration ----------------
m = json.load(open(f"{REPO}/outputs/station/calibration/20261124_170247/mapping_points.json"))
fi, fb = np.array(m["fit"]["image_xy_px"]), np.array(m["fit"]["belt_st_mm"])
ci, cb = np.array(m["check"]["image_xy_px"]), np.array(m["check"]["belt_st_mm"])
def dlt(src, dst):
    A = []
    for (x, y), (u, v) in zip(src, dst):
        A += [[-x, -y, -1, 0, 0, 0, u * x, u * y, u], [0, 0, 0, -x, -y, -1, v * x, v * y, v]]
    return np.linalg.svd(np.array(A))[2][-1].reshape(3, 3)
def ap(H, p):
    q = np.c_[p, np.ones(len(p))] @ H.T
    return q[:, :2] / q[:, 2:]
H = dlt(fi, fb); err = ap(H, ci) - cb; mag = np.linalg.norm(err, axis=1)

import re
fig = plt.figure(figsize=(16 * CM, 18.5 * CM))
a = fig.add_axes([0.09, 0.625, 0.40, 0.335]); b = fig.add_axes([0.605, 0.625, 0.385, 0.335])
a.scatter(fb[:, 0], fb[:, 1], s=10, color=GREY, label="fit corners (32)", zorder=2)
a.scatter(cb[:, 0], cb[:, 1], s=14, color=BLUE, label="check corners (31)", zorder=3)
a.quiver(cb[:, 0], cb[:, 1], err[:, 0], err[:, 1], angles="xy", scale_units="xy", scale=1 / 40, color=RED, width=0.006, zorder=4)
a.set_aspect("equal"); a.set_xlim(-14, 160); a.set_ylim(-14, 150)
a.set_xlabel("Belt coordinate (mm)"); a.set_ylabel("Belt coordinate (mm)")
a.text(0.0, -0.24, f"check error: max {mag.max():.2f} mm, RMS {np.sqrt((mag**2).mean()):.2f} mm\n(limit 1.0 mm; arrows ×40)",
       transform=a.transAxes, fontsize=10, color=INK, va="top")
a.legend(frameon=False, loc="upper left", bbox_to_anchor=(-0.02, 1.03), ncol=2, handletextpad=0.1, columnspacing=0.8, borderaxespad=0.1)
ax_title(a, "a", "Camera mapping check")
# (b) repeatability of the belt scale over ten full calibrations
cal = list(csv.DictReader(open(f"{REPO}/results/calibration_repeatability_2026-11-26/runs.csv")))
kk = np.array([float(r["pulses_per_mm"]) for r in cal]); runs = np.arange(1, len(kk) + 1)
mu, sd = kk.mean(), kk.std(ddof=1)
b.axhspan(mu - sd, mu + sd, color=BLUE, alpha=0.10, lw=0)
b.axhline(mu, color=NAVY, lw=1.1)
b.scatter(runs, kk, s=24, color=BLUE, edgecolor="white", lw=0.5, zorder=3)
b.set_xticks(runs); b.set_xlabel("Calibration run"); b.set_ylabel("Belt scale k (pulses/mm)")
b.set_ylim(147.0, 149.4)
b.text(0.03, 0.97, f"mean {mu:.2f}, SD {sd:.2f}\n({sd / mu * 100:.2f} %)", transform=b.transAxes, fontsize=10, color=INK, va="top")
ax_title(b, "b", "Belt scale, 10 calibrations")
# (c) final position of each of the 20 pads after camera-guided positioning
pos = []
for line in open(f"{REPO}/results/station_positioning_2026-11-26/SUMMARY.md"):
    mm_ = re.match(r"\| (\w\d\d) \| ([^|]+) \| ([+-][\d.]+) \| [\d.]+ \| [^|]+ \| [^|]+ \| \d+ \| ([^|]+) \|", line)
    if mm_: pos.append((mm_[1], mm_[2].strip(), float(mm_[3]), not mm_[4].strip().startswith("original")))
order = ["PLA", "Grey resin", "Flexible 80A", "Flexible 50A"]
pos.sort(key=lambda r: (order.index(r[1]), r[0]))
c = fig.add_axes([0.10, 0.115, 0.875, 0.33])
xs = np.arange(len(pos))
c.axhspan(-0.5, 0.5, color="#3E7C59", alpha=0.12, lw=0)
c.axhline(0, color="#3E7C59", lw=0.9)
c.axhline(2.0, color=INK, lw=0.9, ls=(0, (6, 2, 1, 2)))
c.text(len(pos) - 0.4, 2.08, "stop line", ha="right", va="bottom", fontsize=10, color=INK)
c.text(len(pos) - 0.4, -0.58, "target ±0.5 mm", ha="right", va="top", fontsize=10, color="#3E7C59")
for x, (pad, mat, v, new) in zip(xs, pos):
    c.scatter([x], [v], s=30, marker="^" if new else "o", facecolor="white" if new else NAVY, edgecolor=NAVY, lw=1.0, zorder=3)
c.annotate("translucent pad\nmisdetected", xy=(xs[[r[0] for r in pos].index("B01")], -5.58), xytext=(xs[[r[0] for r in pos].index("B01")] - 4.2, -4.6),
           fontsize=10, color=MUTED, arrowprops=dict(arrowstyle="-", color="#7A858F", lw=0.7))
c.set_xticks(xs, [r[0] for r in pos], fontsize=10, rotation=90)
for i, mname in enumerate(order):
    idx = [j for j, r in enumerate(pos) if r[1] == mname]
    c.text(np.mean(idx), -0.20, mname, ha="center", va="top", fontsize=10, color=INK, transform=c.get_xaxis_transform())
    if i: c.axvline(idx[0] - 0.5, color="#D5DAE0", lw=0.8)
c.set_ylim(-6.3, 2.7); c.set_xlim(-0.6, len(pos) - 0.4)
c.set_ylabel("Final position vs target (mm)")
h1 = c.scatter([], [], s=30, marker="o", color=NAVY, label="original approach")
h2 = c.scatter([], [], s=30, marker="^", facecolor="white", edgecolor=NAVY, lw=1.0, label="adaptive approach + reverse")
c.legend(handles=[h1, h2], frameon=False, loc="lower left", ncol=2, borderaxespad=0.2)
ax_title(c, "c", "Final position of 20 pads (camera-measured)")
for x in (a, b, c): x.spines[["top", "right"]].set_visible(False)
fig.savefig(f"{OUTDIR}/fig5_calibration.png", dpi=300)

# ---------------- Figure 6: conveyor field test ----------------
import matplotlib.patches as mpatches
FT = f"{REPO}/results/field_test_2026-11-24_35cm"
rows = [r for r in csv.DictReader(open(f"{FT}/tables/surfaces_patchcore.csv"))
        if r["size"] == "768" and r["undersized_surface"] == "False" and r["on_pad_draft_provisional"] == "True"]
man = {r["trial"]: r for r in csv.DictReader(open(f"{REPO}/data/field_tests/2026-11-24_35cm_manifest.csv"))}
mats = ["PLA", "Grey resin", "Flexible 80A v2", "Flexible 50A"]
names = ["PLA", "Grey\nresin", "Flexible\n80A", "Flexible\n50A"]
THR, REC = 2.8677, 2.69
W_CM, H_CM = 16.0, 16.0
fig = plt.figure(figsize=(W_CM * CM, H_CM * CM))
ph_cm = 6.4; iw = ph_cm / W_CM; ih = ph_cm / H_CM   # photo panels 6.4 x 6.4 cm
def pad_panel(ax, trial, colour, verdict):
    ins = json.load(open(f"{FT}/runs/size_768/inspections/trial_{trial:02d}.json"))["objects"][0]
    im = Image.open(f"{REPO}/data/field_tests/2026-11-24_35cm_raw/{man[str(trial)]['image_file']}").convert("RGB")
    x0, y0, x1, y1 = ins["body"]["bbox_xyxy_px"]; cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    hh = max(y1 - y0, x1 - x0) * 0.68; hw = hh
    box = (int(cx - hw), int(cy - hh), int(cx + hw), int(cy + hh))
    ax.imshow(im.crop(box))
    for c in ins["contact_surface"]["contours"]:
        pts = np.array(c["points_xy_px"], float) - [box[0], box[1]]
        ax.plot(np.r_[pts[:, 0], pts[0, 0]], np.r_[pts[:, 1], pts[0, 1]], color=colour, lw=1.4)
    sc = ins["surface_damage"]["score"]
    ax.text(0.04, 0.04, f"{verdict}: score {sc:.2f}", transform=ax.transAxes, fontsize=10, color="white",
            va="bottom", bbox=dict(fc=colour, ec="none", pad=2.0, alpha=0.92))
    ax.set_xticks([]); ax.set_yticks([])
    for sp in ax.spines.values(): sp.set_color("#C9CED3"); sp.set_linewidth(0.8)
a = fig.add_axes([0.5 - iw - 0.02, 0.555, iw, ih]); pad_panel(a, 20, RED, "flagged"); ax_title(a, "a", "Scratched")
b = fig.add_axes([0.5 + 0.02, 0.555, iw, ih]); pad_panel(b, 23, "#3E7C59", "passed"); ax_title(b, "b", "Undamaged")
c = fig.add_axes([0.11, 0.085, 0.86, 0.39])
c.axhspan(THR, 3.45, color=RED, alpha=0.06, lw=0)
rng = np.random.default_rng(4)
for i, mname in enumerate(mats):
    s0 = np.array([float(r["patchcore_score"]) for r in rows if r["material"] == mname and r["condition"] == "intact"])
    c.scatter(i + rng.uniform(-0.16, 0.16, len(s0)), s0, s=16, color=GREY, edgecolor="white", lw=0.4, zorder=3)
    s1 = np.array([float(r["patchcore_score"]) for r in rows if r["material"] == mname and r["condition"] == "damaged"])
    if len(s1): c.scatter(i + rng.uniform(-0.16, 0.16, len(s1)), s1, s=34, marker="D", color=RED, edgecolor="white", lw=0.5, zorder=4)
c.axhline(THR, color=INK, lw=0.9, ls=(0, (4, 2))); c.axhline(REC, color=RED, lw=0.9, ls=(0, (1, 1.5)))
c.text(-0.4, THR + 0.02, "current threshold", ha="left", va="bottom", fontsize=10, color=INK)
c.text(0.42, REC + 0.02, "recall-first", ha="left", va="bottom", fontsize=10, color=RED)
c.set_xticks(range(4), names); c.set_xlim(-0.45, 3.65); c.set_ylim(2.05, 3.45); c.set_ylabel("Anomaly score")
h1 = c.scatter([], [], s=16, color=GREY, label="undamaged"); h2 = c.scatter([], [], s=34, marker="D", color=RED, label="scratched")
c.legend(handles=[h1, h2], frameon=False, loc="upper left", ncol=2, borderaxespad=0.1, handletextpad=0.2, columnspacing=1.0)
c.spines[["top", "right"]].set_visible(False); ax_title(c, "c", "Anomaly score by material")
fig.savefig(f"{OUTDIR}/fig6_conveyor.png", dpi=300)
print("ok", round(mag.max(), 3), round(float(np.sqrt((mag**2).mean())), 3))
