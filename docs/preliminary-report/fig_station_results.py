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
fig = plt.figure(figsize=(16 * CM, 19.5 * CM))
a = fig.add_axes([0.09, 0.635, 0.40, 0.32]); b = fig.add_axes([0.605, 0.635, 0.385, 0.32])
from matplotlib.lines import Line2D
from matplotlib.patches import Patch, Rectangle
SQ = 18.0   # printed square size; 9 x 7 inner corners -> a board of 10 x 8 squares
for i in range(10):
    for j in range(8):
        if (i + j) % 2 == 0:
            a.add_patch(Rectangle((-SQ + i * SQ, -SQ + j * SQ), SQ, SQ, fc="#D3D7DC", ec="none", zorder=0))
a.add_patch(Rectangle((-SQ, -SQ), 10 * SQ, 8 * SQ, fill=False, ec="#9AA1A8", lw=0.6, zorder=0))
a.scatter(fb[:, 0], fb[:, 1], s=14, facecolor="white", edgecolor="black", lw=0.8, zorder=2)
a.scatter(cb[:, 0], cb[:, 1], s=14, color="black", zorder=3)
a.quiver(cb[:, 0], cb[:, 1], err[:, 0], err[:, 1], angles="xy", scale_units="xy", scale=1 / 40, color=RED, width=0.007, zorder=4)
a.set_aspect("equal"); a.set_xlim(-SQ - 2, 9 * SQ + 2); a.set_ylim(-SQ - 2, 9.6 * SQ)
a.set_xlabel("Belt coordinate (mm)"); a.set_ylabel("Belt coordinate (mm)")
rms = np.sqrt((mag ** 2).mean())
a.text(0.03, 0.975, f"$e_{{max}}$ = {mag.max():.2f} mm\n$e_{{RMS}}$ = {rms:.2f} mm", transform=a.transAxes, fontsize=10, color=INK, va="top")
a.legend(handles=[Line2D([], [], ls="none", marker="o", markersize=4.5, mfc="white", mec="black", label="fit corner (32)"),
                  Line2D([], [], ls="none", marker="o", markersize=4.5, color="black", label="check corner (31)"),
                  Line2D([], [], ls="none", marker=r"$\rightarrow$", markersize=11, color=RED, label="check error $e$, drawn ×40")],
         frameon=False, loc="upper left", bbox_to_anchor=(-0.02, -0.16), ncol=1, handletextpad=0.3, columnspacing=0.9, borderaxespad=0)
ax_title(a, "a", "Camera mapping check on the printed board")
# (b) repeatability of the belt scale over ten full calibrations
cal = list(csv.DictReader(open(f"{REPO}/results/calibration_repeatability_2026-11-26/runs.csv")))
kk = np.array([float(r["pulses_per_mm"]) for r in cal]); runs = np.arange(1, len(kk) + 1)
mu, sd = kk.mean(), kk.std(ddof=1)
b.axhspan(mu - sd, mu + sd, color=BLUE, alpha=0.12, lw=0)
b.axhline(mu, color=NAVY, lw=1.1)
b.scatter(runs, kk, s=30, marker="x", color="black", lw=1.0, zorder=3)
b.set_xticks(runs); b.set_xlabel("Calibration run"); b.set_ylabel("Belt scale k (pulses/mm)")
b.set_ylim(147.0, 149.4)
b.text(0.03, 0.975, f"$\\mu$ = {mu:.2f} pulses/mm\n$\\sigma$ = {sd:.2f} ({sd / mu * 100:.2f} %)", transform=b.transAxes, fontsize=10, color=INK, va="top")
b.legend(handles=[Line2D([], [], ls="none", marker="x", markersize=6, color="black", mew=1.0, label="calibration run"),
                  Line2D([], [], color=NAVY, lw=1.1, label="mean $\\mu$"),
                  Patch(fc=BLUE, alpha=0.12, label="$\\mu \\pm \\sigma$")],
         frameon=False, loc="upper left", bbox_to_anchor=(-0.02, -0.16), ncol=1, handletextpad=0.4, columnspacing=0.9, borderaxespad=0)
ax_title(b, "b", "Belt scale, 10 calibrations")
# (c) digital-caliper-measured gap between each pad's leading edge and the laser line, 20 runs (1 Dec 2026)
gap = np.array([float(r["gap_before_laser_line_mm"]) for r in csv.DictReader(open(f"{REPO}/results/station_positioning_2026-12-01/ruler_gaps_3mm_target.csv"))])
c = fig.add_axes([0.10, 0.075, 0.875, 0.345])
xs = np.arange(1, len(gap) + 1)
c.axhspan(2.0, 4.0, color=BLUE, alpha=0.12, lw=0)
c.axhline(3.0, color=BLUE, lw=0.9)
c.axhline(0, color=INK, lw=0.9, ls=(0, (6, 2, 1, 2)))
c.text(len(gap) + 0.4, 0.08, "laser line", ha="right", va="bottom", fontsize=10, color=INK)
c.text(0.6, 4.08, "target 3 ± 1 mm", ha="left", va="bottom", fontsize=10, color=INK)
c.scatter(xs, gap, s=30, marker="x", color="black", lw=1.0, zorder=3)
c.text(0.015, 0.975, f"$\\mu$ = {gap.mean():.2f} mm\n$\\sigma$ = {gap.std(ddof=1):.2f} mm", transform=c.transAxes, fontsize=10, color=INK, va="top")
c.set_xticks(xs); c.set_xlim(0.4, len(gap) + 0.6); c.set_ylim(-0.6, 6.4)
c.set_xlabel("Positioning run"); c.set_ylabel("Gap before laser line (mm)")
ax_title(c, "c", "Measured stop gap of 20 pads")
for x in (a, b, c): x.spines[["top", "right"]].set_visible(False)
fig.savefig(f"{OUTDIR}/fig5_calibration.png", dpi=300)

# ---------------- Figure 6 (report Figure 5): PatchCore on the 26 Nov station session ----------------
# Model: weights/patchcore_b123 (memory bank from batches 1-3, 256 px). Faces: reviewed contact labels.
# Limits from its 55 held-out undamaged faces: damaged = maximum, check = 75th percentile.
sys.path.insert(0, f"{REPO}/scripts")
from score_station_session_patchcore import faces
S26 = json.load(open(f"{REPO}/results/patchcore_comparison/scores_station_2026-11-26_b123.json"))
THR, REC = S26["damaged_limit"], S26["check_limit"]
rows = [{"material": r["material"], "condition": r["condition"], "patchcore_score": r["score"]} for r in S26["surfaces"]]
score_of = {(r["photo"], r["pad"]): r["score"] for r in S26["surfaces"]}
face_of = {(m["photo"], m["pad"]): (im, mk) for m, im, mk in faces()}
mats = ["PLA", "Grey resin", "Flexible 80A", "Flexible 50A"]
names = ["PLA", "Grey\nresin", "Flexible\n80A", "Flexible\n50A"]
W_CM, H_CM = 16.0, 16.0
fig = plt.figure(figsize=(W_CM * CM, H_CM * CM))
ph_cm = 6.4; iw = ph_cm / W_CM; ih = ph_cm / H_CM   # photo panels 6.4 x 6.4 cm
def pad_panel(ax, key, colour, verdict):
    im, mask = face_of[key]
    ys, xs = np.nonzero(mask); x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max()
    cx = (x0 + x1) / 2; hh = max(y1 - y0, x1 - x0) * 0.68; hw = hh
    top = y0 - 0.06 * 2 * hh   # pad near the top centre, crop stays on the belt
    box = (int(cx - hw), int(top), int(cx + hw), int(top + 2 * hh))
    ax.imshow(im.crop(box))
    ax.contour(mask[box[1]:box[3], box[0]:box[2]].astype(float), levels=[0.5], colors=[colour], linewidths=1.4)
    ax.text(0.04, 0.04, f"{verdict}: score {score_of[key]:.2f}", transform=ax.transAxes, fontsize=10, color=INK,
            va="bottom", bbox=dict(fc="white", ec=colour, lw=1.4, pad=2.0, alpha=0.95))
    ax.set_xticks([]); ax.set_yticks([])
    for sp in ax.spines.values(): sp.set_color("#C9CED3"); sp.set_linewidth(0.8)
a = fig.add_axes([0.5 - iw - 0.02, 0.555, iw, ih]); pad_panel(a, ("photo_09_A02", "A02"), RED, "damaged"); ax_title(a, "a", "Scratched")
b = fig.add_axes([0.5 + 0.02, 0.555, iw, ih]); pad_panel(b, ("photo_11_A04", "A04"), BLUE, "pass"); ax_title(b, "b", "Undamaged")
LO, HI = 1.70, 3.30
c = fig.add_axes([0.11, 0.085, 0.86, 0.39])
c.axhspan(THR, HI, color=RED, alpha=0.08, lw=0)                    # damaged band
c.axhspan(REC, THR, color="#E0A030", alpha=0.12, lw=0)               # check band
c.axhspan(LO, REC, color=BLUE, alpha=0.08, lw=0)                     # pass band
rng = np.random.default_rng(4)
for i, mname in enumerate(mats):
    s0 = np.array([float(r["patchcore_score"]) for r in rows if r["material"] == mname and r["condition"] == "intact"])
    c.scatter(i + rng.uniform(-0.16, 0.16, len(s0)), s0, s=22, marker="x", color="black", lw=0.9, zorder=3)
    s1 = np.array([float(r["patchcore_score"]) for r in rows if r["material"] == mname and r["condition"] == "damaged"])
    if len(s1): c.scatter(i + rng.uniform(-0.16, 0.16, len(s1)), s1, s=34, marker="D", color=RED, edgecolor="white", lw=0.5, zorder=4)
c.axhline(THR, color=INK, lw=0.9, ls=(0, (4, 2))); c.axhline(REC, color=INK, lw=0.9, ls=(0, (4, 2)))
c.text(-0.4, THR + 0.02, f"damaged threshold ({THR:.2f})", ha="left", va="bottom", fontsize=10, color=INK)
c.text(-0.4, REC - 0.02, f"check threshold ({REC:.2f})", ha="left", va="top", fontsize=10, color=INK)
for y, name in [((THR + HI) / 2 + 0.12, "damaged"), ((REC + THR) / 2, "check"), ((LO + REC) / 2, "pass")]:
    c.text(3.6, y, name, ha="right", va="center", fontsize=10, weight="bold", color=INK)
c.set_xticks(range(4), names); c.set_xlim(-0.45, 3.65); c.set_ylim(LO, HI); c.set_ylabel("Anomaly score")
h1 = c.scatter([], [], s=22, marker="x", color="black", lw=0.9, label="undamaged"); h2 = c.scatter([], [], s=34, marker="D", color=RED, label="scratched")
c.legend(handles=[h1, h2], frameon=False, loc="upper left", ncol=2, borderaxespad=0.1, handletextpad=0.2, columnspacing=1.0)
c.spines[["top", "right"]].set_visible(False); ax_title(c, "c", "Anomaly score by material")
fig.savefig(f"{OUTDIR}/fig6_conveyor.png", dpi=300)
print("ok", round(mag.max(), 3), round(float(np.sqrt((mag**2).mean())), 3))
