"""Figure 5(c) style graph: PatchCore scores by material with pass / check / damaged bands.
Usage: fig_patchcore_bands.py REPO SCORES_JSON OUT TITLE"""
import sys, os, json, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from figstyle import apply, INK, BLUE, RED, CM, ax_title
apply()
REPO, SRC, OUT, TITLE = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4]
d = json.load(open(SRC))
THR, REC = d["damaged_limit"], d["check_limit"]
mats = ["PLA", "Grey resin", "Flexible 80A", "Flexible 50A"]; names = ["PLA", "Grey\nresin", "Flexible\n80A", "Flexible\n50A"]
fig = plt.figure(figsize=(16 * CM, 7.6 * CM)); c = fig.add_axes([0.11, 0.17, 0.86, 0.72])
allsc = [r["score"] for r in d["surfaces"]]
lo, hi = min(1.95, min(allsc) - 0.05), max(3.45, max(allsc) + 0.15)
c.axhspan(THR, hi, color=RED, alpha=0.08, lw=0); c.axhspan(REC, THR, color="#E0A030", alpha=0.12, lw=0); c.axhspan(lo, REC, color=BLUE, alpha=0.08, lw=0)
rng = np.random.default_rng(4)
for i, m in enumerate(mats):
    s0 = [r["score"] for r in d["surfaces"] if r["material"].replace(" v2", "") == m and r["condition"] == "intact"]
    s1 = [r["score"] for r in d["surfaces"] if r["material"].replace(" v2", "") == m and r["condition"] == "damaged"]
    c.scatter(i + rng.uniform(-0.16, 0.16, len(s0)), s0, s=22, marker="x", color="black", lw=0.9, zorder=3)
    if s1: c.scatter(i + rng.uniform(-0.16, 0.16, len(s1)), s1, s=34, marker="D", color=RED, edgecolor="white", lw=0.5, zorder=4)
c.axhline(THR, color=INK, lw=0.9, ls=(0, (4, 2))); c.axhline(REC, color=INK, lw=0.9, ls=(0, (4, 2)))
c.text(-0.4, THR + 0.02, f"damaged threshold ({THR:.2f})", ha="left", va="bottom", fontsize=10)
c.text(-0.4, REC - 0.02, f"check threshold ({REC:.2f})", ha="left", va="top", fontsize=10)
for y, n in [((THR + hi) / 2 + 0.1, "damaged"), ((REC + THR) / 2, "check"), ((lo + REC) / 2, "pass")]:
    c.text(3.6, y, n, ha="right", va="center", fontsize=10, weight="bold")
c.set_xticks(range(4), names); c.set_xlim(-0.45, 3.65); c.set_ylim(lo, hi); c.set_ylabel("Anomaly score")
h1 = c.scatter([], [], s=22, marker="x", color="black", lw=0.9, label="undamaged"); h2 = c.scatter([], [], s=34, marker="D", color=RED, label="scratched")
c.legend(handles=[h1, h2], frameon=False, loc="upper left", ncol=2, borderaxespad=0.1)
c.spines[["top", "right"]].set_visible(False); ax_title(c, "c", TITLE)
fig.savefig(OUT, dpi=300)
