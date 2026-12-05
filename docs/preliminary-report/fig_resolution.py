"""AUROC (scratched vs undamaged, 26 Nov station session) against PatchCore input size per memory bank."""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from figstyle import apply, INK, NAVY, BLUE, RED, CM, ax_title
apply()
REPO, OUT = sys.argv[1], sys.argv[2]
D = f"{REPO}/results/patchcore_comparison"
def auroc(p, n): return sum((a > b) + 0.5 * (a == b) for a in p for b in n) / (len(p) * len(n))
fig = plt.figure(figsize=(16 * CM, 7.5 * CM)); ax = fig.add_axes([0.10, 0.17, 0.62, 0.72])
for s, lab, col, mk in [("b12", "batches 1+2", NAVY, "o"), ("b123", "batches 1+2+3", RED, "s"), ("b23", "batches 2+3", "#E0A030", "^")]:
    xs, ys = [], []
    for z in (192, 256, 384, 512):
        d = json.load(open(f"{D}/scores_station_2026-11-26_{s if z == 256 else f'{s}_s{z}'}.json"))
        sc = [r["score"] for r in d["surfaces"] if r["condition"] == "damaged"]; un = [r["score"] for r in d["surfaces"] if r["condition"] == "intact"]
        xs.append(z); ys.append(auroc(sc, un))
    ax.plot(xs, ys, color=col, marker=mk, lw=1.4, ms=6, label=lab)
ax.set_xticks([192, 256, 384, 512]); ax.set_xlabel("PatchCore input size (pixels)"); ax.set_ylabel("AUROC, scratched vs undamaged")
ax.set_ylim(0.7, 0.9); ax.grid(axis="y", color="#E3E7EB", lw=0.7); ax.spines[["top", "right"]].set_visible(False)
ax.legend(frameon=False, loc="upper left", bbox_to_anchor=(1.02, 1.0), title="Memory bank", title_fontsize=10)
ax.text(0, 1.04, "Input size against separation, 26 Nov station session", transform=ax.transAxes, fontsize=10.5, va="bottom")
fig.savefig(OUT, dpi=300)
