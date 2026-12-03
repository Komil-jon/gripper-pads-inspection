"""Fig. 7: limits of appearance. (a) scores of the same session's 22 reviewed faces from
the final memory bank (batches 1-3; no test photo in it) with its pass / check / damaged bands;
(b) AUROC against input size for three memory banks (results/patchcore_comparison)."""
import sys, os, json, csv, re, numpy as np
REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../.."))
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from pstyle import *
apply()
OUT = sys.argv[1]
fig = plt.figure(figsize=(COL, 1.28))
# (d) scores by material, 26 Nov session, final memory bank (batches 1-3, 256 px), reviewed faces.
# Bands from the bank's own 55 held-out intact faces: damaged > maximum, check > 75th percentile.
D = json.load(open(REPO + "/results/patchcore_comparison/scores_station_2026-11-26_b123.json"))
DMG, CHK = D["damaged_limit"], D["check_limit"]
mats = ["PLA", "Grey resin", "Flexible 80A", "Flexible 50A"]
a = fig.add_axes([0.13, 0.235, 0.47, 0.63])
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
tag(fig, 0.0, 0.925, "a", "Score bands, 22 faces")
# (e) ranking quality against PatchCore input size, three memory banks (12 models)
rows = []
for line in open(REPO + "/results/patchcore_comparison/resolution_comparison.md"):
    m_ = re.match(r"\|\s*batches ([\d+]+)\s*\|\s*(\d+)\s*\|\s*([\d.]+)\s*\|\s*([\d.]+)", line)
    if m_: rows.append((m_[1], int(m_[2]), float(m_[3]), float(m_[4])))
e = fig.add_axes([0.725, 0.235, 0.27, 0.63])
for k, (bank, col) in enumerate([("1+2", ROUNDS[1]), ("1+2+3", ROUNDS[3]), ("2+3", ROUNDS[2])]):
    r = sorted([x for x in rows if x[0] == bank], key=lambda x: x[1])
    e.plot([x[1] for x in r], [x[2] for x in r], "-o", ms=2.6, lw=0.9, color=col, label=f"bank {bank}")
    e.plot([x[1] for x in r], [x[3] for x in r], ":", lw=0.8, color=col)
e.text(200, 1.005, "without 50A", fontsize=6.2, color=MUTED, va="bottom")
e.text(200, 0.725, "all faces", fontsize=6.2, color=MUTED, va="bottom")
e.set_xticks([192, 256, 384, 512]); e.set_xlim(170, 535); e.set_ylim(0.7, 1.06); e.set_yticks([0.7, 0.8, 0.9, 1.0])
e.set_xlabel("input size (px)", labelpad=1); e.set_ylabel("AUROC", labelpad=1)
e.tick_params(axis="x", labelsize=6.2)
tag(fig, 0.63, 0.925, "b", "AUROC vs. input size")
fig.savefig(OUT, dpi=600)
print(len(D["surfaces"]), DMG, CHK, rows)
