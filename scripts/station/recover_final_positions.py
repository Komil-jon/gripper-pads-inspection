"""Final pad position of every station trial, including runs Studio marked as failed.

Studio saves the camera frame taken after the last move of each trial
(outputs/studio/runs/<run_id>/inspection.json). This re-measures the pad's leading
edge in that frame with the same camera mapping and stop line, and reports the
signed position relative to the stop target (+ = past the target, - = short).
The stop target is `clearance` (2 mm) before the marked stop line, so a pad up
to that far past the target has still not reached the line.

Validation: for runs Studio completed, the re-measured value must equal the value
Studio recorded live; the script reports the largest difference.
"""
import argparse
import copy
import csv
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from gripper_station.planning import plan_scan  # noqa: E402

MATERIALS = {"P": "PLA", "G": "Grey resin", "A": "Flexible 80A", "B": "Flexible 50A"}


def final_position(run_folder, config):
    record = json.loads((run_folder / "inspection.json").read_text())
    plan = plan_scan(record, config)["positioning"]
    return plan["leading_s_mm"] - plan["target_leading_s_mm"]


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--studio", type=Path, default=ROOT / "outputs/studio")
    parser.add_argument("--since", default="2026-11-26T12:39", help="first trial time (UTC, ISO prefix)")
    parser.add_argument("--output", type=Path, default=ROOT / "results/station_positioning_2026-11-26")
    args = parser.parse_args()
    config = json.loads((args.studio / "station.local.json").read_text())
    measure = copy.deepcopy(config)
    measure["positioning"].update(allow_reverse=True, max_reverse_mm=1e6)  # measure only, never move
    clearance = config["positioning"]["stop_line"]["clearance_mm"]
    tolerance = config["positioning"]["stop_line"]["tolerance_mm"]
    rows = sorted((json.loads(p.read_text()) for p in (args.studio / "trials").glob("*.json")), key=lambda r: r["created_at"])
    rows = [r for r in rows if r["created_at"] >= args.since]
    if len({r["config_sha256"] for r in rows}) != 1:
        raise SystemExit("Trials span several station configurations; split them with --since first")
    out, differences = [], []
    for r in rows:
        position = r.get("camera_positioning") or {}
        live = position.get("camera_stop_error_mm")
        final, problem = None, ""
        try:
            final = final_position(args.studio / "runs" / r["run_id"], measure)
        except (ValueError, KeyError, FileNotFoundError) as error:
            problem = str(error)
        if live is not None and final is not None:
            differences.append(abs(live - final))
        moved = bool(position.get("steps")) or (final is not None and final > -50)
        if r["motion_outcome"] == "not_attempted":
            result = "not started (" + (r["notes"].split("; ")[-1] if "; " in r["notes"] else "refused") + ")"
        elif final is None:
            result = "no final measurement (" + problem + ")"
        elif not moved or final < -50:
            result = "belt did not move (" + (position.get("error") or "move not completed") + ")"
        elif abs(final) <= tolerance:
            result = "at target (within tolerance)"
        elif final > 0:
            result = "past target, before the line" if final < clearance else "past the stop line"
        else:
            result = "short of target"
        out.append({"time_utc": r["created_at"][11:19], "pad": r["specimen"], "material": MATERIALS.get(r["specimen"][:1], ""),
                    "studio_outcome": r["motion_outcome"], "final_position_mm": None if final is None else round(final, 3),
                    "past_stop_line_mm": None if final is None else round(final - clearance, 3),
                    "live_camera_error_mm": None if live is None else round(live, 3), "result": result,
                    "studio_reason": (position.get("error") or "")[:120], "trial_id": r["trial_id"], "run_id": r["run_id"]})
    args.output.mkdir(parents=True, exist_ok=True)
    with (args.output / "all_runs.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(out[0]))
        writer.writeheader()
        writer.writerows(out)
    print(f"{len(out)} runs; re-measured vs live on {len(differences)} completed runs: max difference "
          f"{max(differences):.4f} mm" if differences else "no completed runs to validate against")
    return out


if __name__ == "__main__":
    main()
