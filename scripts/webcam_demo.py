"""Local camera/video demo of the three-stage pipeline.

Blue = pad (stage 1), orange = predicted contact surface (stage 2), red heat and
OK/CHECK = surface unlike the stored undamaged examples (stage 3).
Keys: q/Esc quit, s save JSON + pictures, m masks, d detector only, x damage on/off,
+/- confidence."""

from pathlib import Path
import argparse, json, platform, sys, time

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import cv2
import numpy as np
from PIL import Image
from gripper_cv.model_selection import choose_directory
from gripper_cv.pipeline import InspectionPipeline, render_damage, render_overlay  # noqa: F401 (re-exported)


def add_damage_scores(damage, image, predictions):
    for p in predictions:
        p["damage"] = damage.score_surface(image, p["contact"])


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--detector", type=Path)
    p.add_argument("--segmenter", type=Path)
    model_source = p.add_mutually_exclusive_group()
    model_source.add_argument("--model-dir", type=Path,
                              help="Model folder (default: weights/active.json, else weights/)")
    model_source.add_argument("--choose-model", action="store_true",
                              help="Choose a trained run/weights folder (Finder on Mac)")
    p.add_argument("--source", default="0", help="Camera index, or a local video file")
    p.add_argument("--device", default="auto")
    p.add_argument("--conf", type=float,
                   help="Detector confidence (default: the model's recommended value)")
    p.add_argument("--width", type=int, default=960)
    p.add_argument("--detector-only", action="store_true")
    p.add_argument(
        "--no-window",
        action="store_true",
        help="For processing a saved video without a GUI",
    )
    p.add_argument("--max-frames", type=int, default=0)
    p.add_argument(
        "--save",
        type=Path,
        help="Optional annotated MP4; nothing is recorded unless requested",
    )
    p.add_argument("--threads", type=int, default=4)
    p.add_argument("--damage-model", type=Path,
                   help="Stage-3 model (default: damage.pt in the model folder, else weights/damage.pt)")
    p.add_argument("--snapshots", type=Path, default=Path("outputs/webcam"),
                   help="Where the s key saves JSON + source + overlay")
    p.add_argument("--no-damage", action="store_true", help="Do not load the damage stage")
    a = p.parse_args()
    if a.conf is not None and not 0 <= a.conf <= 1:
        p.error("--conf must be in [0, 1]")
    import torch

    torch.set_num_threads(a.threads)
    try:
        model_dir = choose_directory() if a.choose_model else a.model_dir
        pipeline = InspectionPipeline.from_args(model_dir, a.detector, a.segmenter, a.damage_model,
                                                a.conf, not a.no_damage, a.device)
    except (ValueError, OSError) as error:
        p.error(f"{error} Install weights with scripts/install_weights.py; see docs/webcam-demo.md.")
    print(pipeline.describe(), flush=True)
    inspector, damage = pipeline.inspector, pipeline.damage
    from inspect_image import save_inspection
    source = int(a.source) if a.source.isdigit() else a.source
    backend = (
        cv2.CAP_AVFOUNDATION
        if isinstance(source, int) and platform.system() == "Darwin"
        else cv2.CAP_ANY
    )
    capture = cv2.VideoCapture(source, backend)
    if not capture.isOpened():
        raise RuntimeError(
            "Cannot open camera/video. On Mac, allow Camera access for Terminal/Python in System Settings → Privacy & Security → Camera; then restart it. Try --source 1 if the wrong camera is selected."
        )
    if isinstance(source, int):
        capture.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
        capture.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
    writer = None
    show_masks, detector_only = True, a.detector_only
    damage_on = damage is not None
    durations = []
    frames = 0
    print(
        "Local demo; no camera frames are uploaded. q/Esc quit | s save JSON + pictures | m masks | d detector only | x damage on/off | +/- confidence",
        flush=True,
    )
    try:
        while True:
            ok, frame = capture.read()
            if not ok:
                break
            if frame.shape[1] > a.width:
                frame = cv2.resize(
                    frame, (a.width, round(frame.shape[0] * a.width / frame.shape[1]))
                )
            started = time.perf_counter()
            image = Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
            if detector_only:
                result = inspector.detector.predict(
                    image,
                    device=(
                        "0"
                        if inspector.device.type == "cuda"
                        else str(inspector.device)
                    ),
                    conf=pipeline.conf,
                    imgsz=768,
                    max_det=20,
                    verbose=False,
                )[0]
                empty = np.zeros(frame.shape[:2], bool)
                predictions = [
                    {
                        "box": b.tolist(),
                        "score": float(s),
                        "component": empty,
                        "contact": empty,
                    }
                    for b, s in zip(
                        result.boxes.xyxy.cpu().numpy(), result.boxes.conf.cpu().numpy()
                    )
                ]
            else:
                predictions = pipeline.predict(image, damage=damage_on)
            elapsed = time.perf_counter() - started
            durations.append(elapsed)
            shown = pipeline.draw(frame, predictions, show_masks and not detector_only,
                                  damage_on and not detector_only)
            cv2.rectangle(shown, (0, 0), (shown.shape[1], 59), (25, 25, 25), -1)
            stage = (
                "Detector only"
                if detector_only
                else "Detector + contact + damage"
                if damage_on
                else "Detector + contact segmentation"
            )
            cv2.putText(
                shown,
                f"{stage} | {len(predictions)} pads | conf {pipeline.conf:.2f} | {elapsed*1000:.0f} ms",
                (10, 23),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.52,
                (245, 245, 245),
                1,
            )
            cv2.putText(
                shown,
                "Blue: pad  Orange: contact  Red: unlike good surface | q s m d x +/-",
                (10, 47),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.46,
                (245, 245, 245),
                1,
            )
            if a.save:
                if writer is None:
                    a.save.parent.mkdir(parents=True, exist_ok=True)
                    fps = capture.get(cv2.CAP_PROP_FPS)
                    fps = fps if np.isfinite(fps) and 1 <= fps <= 120 else 25
                    writer = cv2.VideoWriter(
                        str(a.save),
                        cv2.VideoWriter_fourcc(*"mp4v"),
                        fps,
                        (shown.shape[1], shown.shape[0]),
                    )
                    if not writer.isOpened():
                        raise RuntimeError("Cannot create output video")
                writer.write(shown)
            frames += 1
            if not a.no_window:
                cv2.imshow("Gripper inspection demo", shown)
                key = cv2.waitKey(1) & 0xFF
                if key in (ord("q"), 27):
                    break
                if key == ord("m"):
                    show_masks = not show_masks
                if key == ord("d"):
                    detector_only = not detector_only
                if key == ord("x") and damage is not None:
                    damage_on = not damage_on
                if key in (ord("+"), ord("=")):
                    pipeline.conf = min(0.95, pipeline.conf + 0.05)
                if key in (ord("-"), ord("_")):
                    pipeline.conf = max(0.05, pipeline.conf - 0.05)
                if key == ord("s"):
                    # Re-run on the unannotated frame so the JSON matches the saved picture exactly.
                    name = a.snapshots / f"webcam_{time.strftime('%Y%m%d_%H%M%S')}.json"
                    record, overlay_path = save_inspection(
                        pipeline, image, name, {"camera_source": str(a.source)})
                    print(f"Saved {name} ({record['summary']['pads']} pads, "
                          f"{record['summary']['verdict']}) + {overlay_path.name}", flush=True)
            if a.max_frames and frames >= a.max_frames:
                break
    finally:
        capture.release()
        if writer:
            writer.release()
        if not a.no_window:
            cv2.destroyAllWindows()
    timing = durations[1:] or durations
    print(
        json.dumps(
            {
                "frames_processed": frames,
                "device": str(inspector.device),
                "median_inference_ms_excluding_first": (
                    float(np.median(timing) * 1000) if timing else None
                ),
                "recording_requested": bool(a.save),
                "damage_stage_loaded": damage is not None,
                "note": "Inference timing is not camera capture FPS. Damage scores flag surfaces unlike the stored undamaged examples; they do not certify condition or measure severity.",
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()

