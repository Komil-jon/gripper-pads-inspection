"""Capture a stationary scene or inspect a file; export image-space geometry as JSON."""

from pathlib import Path
import argparse
import platform
import sys
import time
import uuid

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import cv2
import numpy as np
from PIL import Image, ImageOps
from gripper_cv.coordinates import atomic_json, file_sha256, make_record, mask_geometry
from gripper_cv.inference import PadInspector
from webcam_demo import add_damage_scores, render_damage, render_overlay


def capture_frame(index):
    backend = cv2.CAP_AVFOUNDATION if platform.system() == "Darwin" else cv2.CAP_ANY
    capture = cv2.VideoCapture(index, backend)
    if not capture.isOpened():
        capture.release()
        raise RuntimeError(
            "Cannot open camera. Allow Camera access for Terminal/Python, or try --camera 1."
        )
    print(
        "Keep the object stationary. Space: capture the shown frame; q/Esc: cancel.",
        flush=True,
    )
    try:
        while True:
            ok, frame = capture.read()
            if not ok:
                raise RuntimeError("Camera returned no frame")
            cv2.imshow("Stationary inspection - Space captures", frame)
            key = cv2.waitKey(1) & 0xFF
            if key == 32:
                return Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
            if key in (27, ord("q")):
                return None
    finally:
        capture.release()
        cv2.destroyAllWindows()


def damage_record(result):
    if result is None:
        return {"status": "not_scored", "reason": "no contact surface large enough to score"}
    peak = np.unravel_index(int(np.argmax(result["heatmap"])), result["heatmap"].shape)
    above = (
        result["heatmap"] >= result["threshold"] if result["threshold"] else None
    )
    return {
        "status": "flagged" if result["flagged"] else "within_normal" if result["threshold"] else "no_threshold",
        "score": result["score"],
        "threshold": result["threshold"],
        "normalised_score": result["normalised_score"],
        "scored_patch_cells": result["scored_cells"],
        "peak_xy_px": [int(peak[1]), int(peak[0])],
        "region_above_threshold": mask_geometry(above) if above is not None and above.any() else None,
        "review_required": True,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--image", type=Path)
    source.add_argument("--camera", type=int)
    parser.add_argument("--output", type=Path, default=Path("outputs/inspection.json"))
    parser.add_argument("--detector", type=Path, default=Path("weights/detector.pt"))
    parser.add_argument("--segmenter", type=Path, default=Path("weights/unet.pt"))
    parser.add_argument(
        "--conf",
        type=float,
        default=0.5,
        help="Demo starting point; not a validated optimum",
    )
    parser.add_argument("--threshold", type=float, default=0.5)
    parser.add_argument("--device", default="auto")
    parser.add_argument("--threads", type=int, default=4)
    parser.add_argument("--damage-model", type=Path, default=Path("weights/damage.pt"),
                        help="Stage-3 surface damage model; used when the file exists")
    parser.add_argument("--no-damage", action="store_true")
    args = parser.parse_args()
    if not 0 <= args.conf <= 1 or not 0 <= args.threshold <= 1:
        parser.error("Thresholds must be in [0, 1]")
    for path in (args.detector, args.segmenter):
        if not path.is_file():
            parser.error(f"Missing model {path}. See docs/local-project.md.")
    if args.image:
        with Image.open(args.image) as opened:
            image = ImageOps.exif_transpose(opened).convert("RGB")
    else:
        image = capture_frame(args.camera)
        if image is None:
            print("Cancelled; no inspection written.")
            return
    import torch

    torch.set_num_threads(args.threads)
    inspector = PadInspector(
        args.segmenter,
        args.detector,
        args.device,
        threshold=args.threshold,
        conf=args.conf,
    )
    damage = None
    if not args.no_damage and args.damage_model.is_file():
        from gripper_cv.anomaly import SurfaceDamageModel

        damage = SurfaceDamageModel.load(args.damage_model, inspector.device)
    started = time.perf_counter()
    predictions = inspector.predict(image)
    if damage is not None:
        add_damage_scores(damage, image, predictions)
    elapsed = time.perf_counter() - started
    inspection_id = uuid.uuid4().hex
    args.output.parent.mkdir(parents=True, exist_ok=True)
    # Unique sidecars ensure a previous JSON remains tied to its previous frame
    # until its atomic replacement. No resizing: coordinates refer to this PNG.
    prefix = args.output.stem + "_" + inspection_id
    saved = args.output.parent / (prefix + "_source.png")
    overlay = args.output.parent / (prefix + "_overlay.jpg")
    image.save(saved)
    shown = render_overlay(
        cv2.cvtColor(np.asarray(image), cv2.COLOR_RGB2BGR), predictions
    )
    if damage is not None:
        shown = render_damage(shown, predictions)
    if not cv2.imwrite(str(overlay), shown):
        raise RuntimeError("Cannot write preview image")
    record = make_record(
        predictions,
        image.size,
        {
            "inspection_id": inspection_id,
            "file": saved.name,
            "sha256": file_sha256(saved),
            "overlay_file": overlay.name,
            "input_file": args.image.name if args.image else None,
            "camera_index": args.camera,
        },
        {
            "detector_file": args.detector.name,
            "detector_sha256": file_sha256(args.detector),
            "segmenter_file": args.segmenter.name,
            "segmenter_sha256": file_sha256(args.segmenter),
            "device": str(inspector.device),
        },
        args.conf,
        args.threshold,
    )
    if damage is not None:
        record["model"]["damage_model_file"] = args.damage_model.name
        record["model"]["damage_model_sha256"] = file_sha256(args.damage_model)
        record["model"]["damage_threshold_source"] = damage.info.get("threshold_source")
        for obj, prediction in zip(record["objects"], predictions):
            obj["surface_damage"] = damage_record(prediction.get("damage"))
        record["limitations"].append(
            "surface_damage scores dissimilarity to stored undamaged surfaces; it is not a crack/scratch classification, probability or severity."
        )
    record["inference_seconds"] = elapsed
    atomic_json(args.output, record)
    print(f"{len(predictions)} detections; JSON: {args.output}; preview: {overlay}")
    print(
        "Image pixels only. Camera-to-scanner calibration is not implemented; review before using any proposed region."
    )


if __name__ == "__main__":
    main()
