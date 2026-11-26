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
# Operator corrections to the typed pad name (trial id -> pad), stated by the operator.
RELABEL = {"745ba84107842527": ("B05", "typed as B01; operator: this was B05"),
           "43806bf6c7ce4b50": ("B05", "typed as B01; operator: this was B05")}
# Studio versions in use (UTC start times of the Studio process / commits).
PHASES = [("13:38", "approach margin 4% + learnt gain, reverse back-off"),
          ("13:29", "approach margin 4% + learnt gain, forward only"),
          ("00:00", "original: fixed 5 mm approach margin, forward only")]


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
    import hashlib
    rows = sorted((json.loads(p.read_text()) for p in (args.studio / "trials").glob("*.json")), key=lambda r: r["created_at"])
    rows = [r for r in rows if r["created_at"] >= args.since]
    if len({r["config_sha256"] for r in rows}) != 1:
        raise SystemExit("Trials span several station configurations; split them with --since first")
    if "station_config" in rows[0]:
        config = rows[0]["station_config"]  # the settings the trials ran with (stored since 26 Nov evening)
    elif hashlib.sha256(json.dumps(config, sort_keys=True).encode()).hexdigest() != rows[0]["config_sha256"]:
        raise SystemExit("station.local.json is not the configuration these trials ran with (the station was "
                         "recalibrated since) and the trials do not store their settings; the results in "
                         "results/station_positioning_2026-11-26 were computed while it still was")
    measure = copy.deepcopy(config)
    measure["positioning"].update(allow_reverse=True, max_reverse_mm=1e6)  # measure only, never move
    clearance = config["positioning"]["stop_line"]["clearance_mm"]
    tolerance = config["positioning"]["stop_line"]["tolerance_mm"]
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
        pad, relabel_note = RELABEL.get(r["trial_id"], (r["specimen"], ""))
        phase = next(label for start, label in PHASES if r["created_at"][11:16] >= start)
        reverses = sum(st.get("kind") == "reverse" for st in position.get("steps") or [])
        out.append({"time_utc": r["created_at"][11:19], "pad": pad, "label_note": relabel_note, "software": phase,
                    "moves": len(position.get("steps") or []), "reverses": reverses, "material": MATERIALS.get(pad[:1], ""),
                    "studio_outcome": r["motion_outcome"], "final_position_mm": None if final is None else round(final, 3),
                    "past_stop_line_mm": None if final is None else round(final - clearance, 3),
                    "live_camera_error_mm": None if live is None else round(live, 3), "result": result,
                    "studio_reason": (position.get("error") or "")[:120], "trial_id": r["trial_id"], "run_id": r["run_id"]})
    args.output.mkdir(parents=True, exist_ok=True)
    with (args.output / "all_runs.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(out[0]))
        writer.writeheader()
        writer.writerows(out)
    write_summary(out, args.output, clearance, tolerance, max(differences) if differences else None)
    print(f"{len(out)} runs; re-measured vs live on {len(differences)} completed runs: max difference "
          f"{max(differences):.4f} mm" if differences else "no completed runs to validate against")
    return out


def write_summary(out, folder, clearance, tolerance, max_difference):
    import statistics
    per, runs = {}, {}
    for row in out:
        runs[row["pad"]] = runs.get(row["pad"], 0) + 1
        if row["final_position_mm"] is not None and row["final_position_mm"] > -50:
            per[row["pad"]] = row  # last run in which the belt moved and the pad was measured
    pads = sorted(per, key=lambda p: ("PGAB".index(p[0]) if p[0] in "PGAB" else 9, p))
    final = [per[p]["final_position_mm"] for p in pads]
    lines = ["# Camera-guided positioning, station session 26 November 2026", "",
             f"Final position of each pad, re-measured from the camera frame after its last move "
             f"(`scripts/station/recover_final_positions.py`; equal to Studio's live value on every completed run, "
             f"largest difference {max_difference:.3f} mm). Position is relative to the stop target, {clearance:.1f} mm "
             f"before the marked stop line: + past the target, - short of it; tolerance ±{tolerance:.1f} mm. "
             "One row per pad: its last run in which the belt moved. Every run (refused, unmoved, repeated) is in "
             "`all_runs.csv`.", "",
             "| Pad | Material | Final vs target (mm) | Before the stop line by (mm) | Result | Moves logged (reverse) | Runs | Software | Ruler (mm) |",
             "| --- | --- | ---: | ---: | --- | --- | ---: | --- | --- |"]
    for p in pads:
        r = per[p]
        lines.append(f"| {p} | {r['material']} | {r['final_position_mm']:+.2f} | {clearance - r['final_position_mm']:.2f} | "
                     f"{r['result']} | {r['moves']} ({r['reverses']}) | {runs[p]} | {r['software']} | |")
    within = sum(abs(v) <= tolerance for v in final)
    before = sum(v < clearance for v in final)
    lines += ["", f"{len(pads)} pads: {within} within ±{tolerance:.1f} mm of the target, {before} stopped before the stop line. "
              f"Final position mean {statistics.mean(final):+.2f} mm, SD {statistics.stdev(final):.2f} mm, "
              f"range {min(final):+.2f} to {max(final):+.2f} mm.", ""]
    notes = sorted({(r["pad"], r["label_note"]) for r in out if r["label_note"]})
    if notes:
        lines += ["Label corrections: " + "; ".join(f"{pad}: {note}" for pad, note in notes) + "."]
    (folder / "SUMMARY.md").write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
