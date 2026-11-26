"""Camera-measured vs ruler-measured stop gap for each pad (station session 26 Nov 2026).

Reads results/station_positioning_2026-11-26/ruler_gaps.csv: the camera's gap before the
stop line (from recover_final_positions.py) and the operator's ruler gap (entered by
hand). Pads without a ruler value are left out, never estimated. The ruler is the
independent reference; camera - ruler is the camera's measurement error.
"""
import argparse
import csv
import json
import math
from pathlib import Path
import statistics

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[2]
FOLDER = ROOT / "results/station_positioning_2026-11-26"
INK, MUTED, GRID = "#1f2328", "#5b616b", "#e6e8eb"
RULER, CAMERA, ZONE = "#1f2328", "#2f6db5", "#e8f1e8"
ORDER = ["PLA", "Grey resin", "Flexible 80A", "Flexible 50A"]


def load(path):
    rows = []
    for row in csv.DictReader(path.open()):
        ruler = row["ruler_gap_before_line_mm"].strip()
        if not ruler:
            continue
        rows.append({**row, "camera": float(row["camera_gap_before_line_mm"]), "ruler": float(ruler)})
    rows.sort(key=lambda r: (ORDER.index(r["material"]) if r["material"] in ORDER else 9, r["pad"]))
    return rows


def agreement(rows):
    diff = [r["camera"] - r["ruler"] for r in rows]
    out = {"n": len(rows), "camera_minus_ruler_mean_mm": statistics.mean(diff),
           "camera_minus_ruler_sd_mm": statistics.stdev(diff) if len(diff) > 1 else None,
           "camera_minus_ruler_mae_mm": statistics.mean(abs(d) for d in diff),
           "camera_minus_ruler_max_abs_mm": max(abs(d) for d in diff),
           "ruler_gap_mean_mm": statistics.mean(r["ruler"] for r in rows),
           "ruler_gap_min_mm": min(r["ruler"] for r in rows), "ruler_gap_max_mm": max(r["ruler"] for r in rows),
           "ruler_all_before_line": all(r["ruler"] > 0 for r in rows)}
    return out


def plot(rows, target, tolerance, out_stem):
    fig, ax = plt.subplots(figsize=(11, 4.8))
    xs = list(range(len(rows)))
    ax.axhspan(target - tolerance, target + tolerance, color=ZONE, zorder=0, lw=0)
    ax.axhline(0, color="#b8352f", lw=1.6, zorder=1)
    ax.text(len(rows) - 0.5, 0.05, "stop line", color="#b8352f", ha="right", va="bottom", fontsize=10)
    ax.text(len(rows) - 0.5, target + tolerance + 0.05, f"target {target:.1f} ± {tolerance:.1f} mm",
            color="#3d7a46", ha="right", va="bottom", fontsize=10)
    for x, r in zip(xs, rows):
        ax.plot([x, x], [r["ruler"], r["camera"]], color="#c9ced6", lw=2, zorder=2)
    ax.scatter(xs, [r["ruler"] for r in rows], s=70, color=RULER, edgecolor="white", linewidth=1.5, zorder=4, label="ruler (reference)")
    ax.scatter(xs, [r["camera"] for r in rows], s=70, facecolor="white", edgecolor=CAMERA, linewidth=2, zorder=3, label="camera")
    ax.set_xticks(xs, [r["pad"] for r in rows], fontsize=10, color=INK)
    # material groups under the axis
    start = 0
    for i in range(1, len(rows) + 1):
        if i == len(rows) or rows[i]["material"] != rows[start]["material"]:
            ax.text((start + i - 1) / 2, -0.16, rows[start]["material"], transform=ax.get_xaxis_transform(),
                    ha="center", va="top", fontsize=10.5, color=MUTED)
            if i < len(rows):
                ax.axvline(i - 0.5, color=GRID, lw=1, zorder=0)
            start = i
    high = max(max(r["ruler"], r["camera"]) for r in rows)
    ax.set_ylim(-0.4, max(target + tolerance + 0.6, min(high, 9) + 0.4))
    ax.set_xlim(-0.6, len(rows) - 0.4)
    ax.set_ylabel("Gap before the stop line (mm)", fontsize=11.5, color=INK)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(MUTED)
    ax.tick_params(colors=MUTED)
    ax.grid(axis="y", color=GRID, lw=0.8, zorder=0)
    ax.legend(loc="upper left", frameon=False, fontsize=10.5, ncol=2)
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    fig.savefig(str(out_stem) + ".png", dpi=300)
    fig.savefig(str(out_stem) + ".svg")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--input", type=Path, default=FOLDER / "ruler_gaps.csv")
    parser.add_argument("--output", type=Path, default=FOLDER)
    parser.add_argument("--target", type=float, default=2.0, help="stop clearance: target gap before the line (mm)")
    parser.add_argument("--tolerance", type=float, default=0.5)
    args = parser.parse_args()
    rows = load(args.input)
    if len(rows) < 2:
        raise SystemExit(f"Only {len(rows)} pads have a ruler value in {args.input}; fill ruler_gap_before_line_mm first")
    stats = agreement(rows)
    args.output.mkdir(parents=True, exist_ok=True)
    plot(rows, args.target, args.tolerance, args.output / "camera_vs_ruler")
    (args.output / "camera_vs_ruler.json").write_text(json.dumps(stats, indent=1) + "\n")
    print(json.dumps({k: (round(v, 3) if isinstance(v, float) else v) for k, v in stats.items()}, indent=1))
    print(args.output / "camera_vs_ruler.png")


if __name__ == "__main__":
    main()
