"""Repeatability of the station calibration from Studio's calibration history.

Reads calibration_history.jsonl (one line per camera calibration, belt calibration and
ruler check, appended by Studio) and reports each full camera + belt calibration run and
the spread of the results. Writes SUMMARY.md and runs.csv next to the history copy.
"""
import argparse
import csv
import json
from pathlib import Path
import statistics

ROOT = Path(__file__).resolve().parents[2]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--history", type=Path, default=ROOT / "results/station_2026-11-26/raw/calibration_history.jsonl")
    parser.add_argument("--output", type=Path, default=ROOT / "results/calibration_repeatability_2026-11-26")
    args = parser.parse_args()
    entries = [json.loads(line) for line in args.history.read_text().splitlines() if line.strip()]
    rows, camera = [], None
    for e in entries:
        if e["kind"] == "camera":
            camera = e
        elif e["kind"] == "belt":
            align = e.get("travel_alignment") or {}
            rows.append({"run": len(rows) + 1, "belt_finished_utc": e["recorded_at"][11:19],
                         "camera_check_max_mm": camera and camera["check_max_error_mm"],
                         "camera_check_rms_mm": camera and camera["check_rms_error_mm"],
                         "pulses_per_mm": e["pulses_per_mm"], "fit_residual_max_mm": e["residual_max_mm"],
                         "fit_residual_rms_mm": e["residual_rms_mm"], "run_scale_sd_percent": e.get("run_scale_sd_percent"),
                         "belt_angle_deg": align.get("measured_deg"), "board_returns": len(e.get("board_returns") or []),
                         "moves": e["runs"]})
            camera = None
    args.output.mkdir(parents=True, exist_ok=True)
    with (args.output / "runs.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    ppm = [r["pulses_per_mm"] for r in rows]
    cam = [r["camera_check_max_mm"] for r in rows if r["camera_check_max_mm"] is not None]
    mean, sd = statistics.mean(ppm), statistics.stdev(ppm)
    lines = ["# Calibration repeatability, 26 November 2026", "",
             f"{len(rows)} full calibrations (camera from the checkerboard, then belt scale from 9 camera-measured moves), "
             "pressed one after another with the board left on the belt. Source: `results/station_2026-11-26/raw/calibration_history.jsonl` "
             "(`scripts/station/summarise_calibration_history.py`).", "",
             "| Run | Camera check max / RMS (mm) | Belt (pulses/mm) | Fit residual max (mm) | Belt angle (deg) | Board returns |",
             "| ---: | --- | ---: | ---: | ---: | ---: |"]
    for r in rows:
        c = "—" if r["camera_check_max_mm"] is None else f"{r['camera_check_max_mm']:.3f} / {r['camera_check_rms_mm']:.3f}"
        lines.append(f"| {r['run']} | {c} | {r['pulses_per_mm']:.2f} | {r['fit_residual_max_mm']:.3f} | "
                     f"{(r['belt_angle_deg'] or 0):+.2f} | {r['board_returns']} |")
    lines += ["", f"Belt scale: mean {mean:.2f} pulses/mm, SD {sd:.2f} ({100 * sd / mean:.2f} %), range {min(ppm):.2f}-{max(ppm):.2f}. "
              f"Over a 240 mm approach the SD corresponds to {240 * sd / mean:.2f} mm.",
              f"Camera check error (31 unused corners): max {min(cam):.3f}-{max(cam):.3f} mm.",
              "Independent ruler checks: none recorded in this series."]
    (args.output / "SUMMARY.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
