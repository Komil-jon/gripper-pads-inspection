"""Score good vs scratched/cracked pad photos with the stage-3 damage model.

Put ONE pad per photo, undamaged pads in --good and deliberately damaged pads
in --damaged. Each photo goes through the full pipeline (detector -> U-Net ->
damage model); its score is the highest surface score in the photo. Photos
where no contact surface was found are reported separately, never dropped.

--set-threshold chooses the lowest threshold whose false-alarm rate on the
good photos stays within --max-false-alarm-rate and writes it into the model.
Numbers measured on the same photos used to choose the threshold are
optimistic; confirm on a separately captured set without --set-threshold.
"""

from pathlib import Path
import argparse
import json
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import cv2
import numpy as np
from build_damage_model import add_pipeline_args, list_images, load_pipeline, open_upright


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--good", type=Path, required=True, action="append")
    parser.add_argument("--damaged", type=Path, required=True, action="append")
    parser.add_argument("--damage-model", type=Path, default=Path("weights/damage.pt"))
    add_pipeline_args(parser)
    parser.add_argument("--set-threshold", action="store_true",
                        help="Choose a threshold from these photos and save it in the model")
    parser.add_argument("--max-false-alarm-rate", type=float, default=0.05)
    parser.add_argument("--output", type=Path, default=Path("outputs/damage_eval"))
    parser.add_argument("--threads", type=int, default=4)
    args = parser.parse_args()
    if not args.damage_model.is_file():
        parser.error(f"Missing {args.damage_model}; run scripts/build_damage_model.py first")

    import torch
    from gripper_cv.anomaly import SurfaceDamageModel, auroc, choose_threshold, threshold_report
    from webcam_demo import render_damage, render_overlay

    torch.set_num_threads(args.threads)
    inspector = load_pipeline(args, parser)
    damage = SurfaceDamageModel.load(args.damage_model, inspector.device)
    args.output.mkdir(parents=True, exist_ok=True)
    rows = []
    for label, folders in (("good", args.good), ("damaged", args.damaged)):
        for path in list_images(folders):
            image = open_upright(path)
            predictions = inspector.predict(image)
            scores = []
            for p in predictions:
                result = damage.score_surface(image, p["contact"])
                p["damage"] = result
                if result is not None:
                    scores.append(result["score"])
            row = {"file": str(path), "label": label, "pads_detected": len(predictions),
                   "surfaces_scored": len(scores),
                   "score": max(scores) if scores else None}
            rows.append(row)
            frame = cv2.cvtColor(np.asarray(image), cv2.COLOR_RGB2BGR)
            shown = render_damage(render_overlay(frame, predictions), predictions)
            cv2.imwrite(str(args.output / f"{label}_{path.stem}.jpg"), shown)
            print(f"{label:8s} {path.name}: pads={len(predictions)} score={row['score']}",
                  flush=True)

    good = [r["score"] for r in rows if r["label"] == "good" and r["score"] is not None]
    bad = [r["score"] for r in rows if r["label"] == "damaged" and r["score"] is not None]
    unscored = [r["file"] for r in rows if r["score"] is None]
    summary = {
        "damage_model": str(args.damage_model),
        "material": damage.info.get("material"),
        "good_photos_scored": len(good),
        "damaged_photos_scored": len(bad),
        "photos_without_scored_surface": unscored,
        "auroc": auroc(good, bad),
        "note": "Photo-level; small sample. Scores are dissimilarity to stored undamaged surfaces, not probabilities.",
    }
    if damage.threshold is not None and good and bad:
        summary["at_stored_threshold"] = threshold_report(good, bad, damage.threshold)
        summary["stored_threshold_source"] = damage.info.get("threshold_source")
    if args.set_threshold:
        if not good or not bad:
            parser.error("--set-threshold needs scored good and damaged photos")
        chosen = choose_threshold(good, bad, args.max_false_alarm_rate)
        damage.threshold = chosen
        damage.info["threshold_source"] = (
            f"evaluate_damage.py on {len(good)} good / {len(bad)} damaged photos; "
            f"max false-alarm rate {args.max_false_alarm_rate}"
        )
        damage.info["threshold_photos"] = {"good": [str(p) for p in args.good],
                                           "damaged": [str(p) for p in args.damaged]}
        damage.save(args.damage_model)
        summary["chosen_threshold"] = threshold_report(good, bad, chosen)
        summary["chosen_threshold_warning"] = (
            "Chosen on these photos, so these numbers are optimistic. "
            "Report results from a separate capture session.")
    (args.output / "per_photo.json").write_text(json.dumps(rows, indent=2))
    (args.output / "summary.json").write_text(json.dumps(summary, indent=2))
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
