"""Local camera/video demo. Blue = fingertip; orange = predicted contact surface;
red heat = surface unlike the undamaged examples (optional damage stage)."""

from pathlib import Path
import argparse, json, platform, sys, time

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import cv2
import numpy as np
from PIL import Image
from gripper_cv.inference import PadInspector, instance_maps
from gripper_cv.model_selection import pair_from_directory, choose_directory, describe_pair


def render_overlay(frame, predictions, show_masks=True):
    out = frame.copy()
    if show_masks:
        body, contact = instance_maps(predictions, (frame.shape[1], frame.shape[0]))
        foreground = body > 0
        out[foreground] = (
            0.6 * out[foreground] + 0.4 * np.array([245, 170, 20])
        ).astype("uint8")
        foreground = contact > 0
        out[foreground] = (
            0.4 * out[foreground] + 0.6 * np.array([25, 130, 255])
        ).astype("uint8")
    for p in predictions:
        x1, y1, x2, y2 = np.round(p["box"]).astype(int)
        cv2.rectangle(out, (x1, y1), (x2, y2), (245, 170, 20), 2)
        cv2.putText(
            out,
            f"pad {p['score']:.2f}",
            (max(0, x1), max(18, y1 - 7)),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.55,
            (245, 220, 40),
            2,
        )
    return out


def render_damage(out, predictions):
    """Red heat where a contact surface differs from the stored undamaged ones."""
    out = out.copy()
    for p in predictions:
        d = p.get("damage")
        if not d:
            continue
        heat = d["heatmap"]
        scale = d["threshold"] or float(heat.max()) or 1.0
        alpha = np.clip((heat / scale - 0.5) / 0.5, 0, 1) * 0.75
        region = alpha > 0
        if region.any():
            red = np.array([30, 30, 235], np.float32)
            a = alpha[region][:, None]
            out[region] = ((1 - a) * out[region] + a * red).astype("uint8")
        x1, y1, x2, y2 = np.round(p["box"]).astype(int)
        if d["normalised_score"] is None:
            text, colour = f"surface {d['score']:.2f} (no threshold)", (200, 200, 200)
        elif d["flagged"]:
            text, colour = f"CHECK surface {d['normalised_score']:.2f}", (40, 40, 240)
        else:
            text, colour = f"surface OK {d['normalised_score']:.2f}", (60, 200, 60)
        y = min(out.shape[0] - 6, y2 + 18)
        cv2.putText(out, text, (max(0, x1), y), cv2.FONT_HERSHEY_SIMPLEX, 0.55,
                    (0, 0, 0), 4)
        cv2.putText(out, text, (max(0, x1), y), cv2.FONT_HERSHEY_SIMPLEX, 0.55,
                    colour, 2)
    return out


def add_damage_scores(damage, image, predictions):
    for p in predictions:
        p["damage"] = damage.score_surface(image, p["contact"])


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--detector", type=Path, default=Path("weights/detector.pt"))
    p.add_argument("--segmenter", type=Path, default=Path("weights/unet.pt"))
    model_source = p.add_mutually_exclusive_group()
    model_source.add_argument("--model-dir", type=Path,
                              help="Extracted Colab run or weights folder; use both models from it")
    model_source.add_argument("--choose-model", action="store_true",
                              help="Choose a trained run/weights folder (Finder on Mac)")
    p.add_argument("--source", default="0", help="Camera index, or a local video file")
    p.add_argument("--device", default="auto")
    p.add_argument(
        "--conf",
        type=float,
        default=0.5,
        help="Demo starting point; validate on real validation images",
    )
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
    p.add_argument(
        "--damage-model",
        type=Path,
        default=Path("weights/damage.pt"),
        help="Stage-3 surface damage model; used automatically when the file exists",
    )
    p.add_argument("--no-damage", action="store_true", help="Do not load the damage stage")
    a = p.parse_args()
    if not 0 <= a.conf <= 1:
        p.error("--conf must be in [0, 1]")
    try:
        if a.model_dir or a.choose_model:
            a.detector, a.segmenter = pair_from_directory(
                a.model_dir if a.model_dir else choose_directory()
            )
    except (ValueError, OSError) as error:
        p.error(str(error))
    import torch

    torch.set_num_threads(a.threads)
    for f in [a.detector, a.segmenter]:
        if not f.is_file():
            p.error(
                f"Missing model: {f}. Download/extract the reviewed-model weights "
                "into this project, or use --choose-model / --model-dir /path/to/run. "
                "See docs/model-selection.md. No retraining is required."
            )
    describe_pair(a.detector, a.segmenter)
    inspector = PadInspector(a.segmenter, a.detector, a.device, conf=a.conf)
    damage = None
    if not a.no_damage and a.damage_model.is_file():
        from gripper_cv.anomaly import SurfaceDamageModel

        damage = SurfaceDamageModel.load(a.damage_model, inspector.device)
        print(
            f"Damage model: {a.damage_model} (material {damage.info.get('material')}, "
            f"threshold {damage.threshold}; {damage.info.get('threshold_source')})",
            flush=True,
        )
    elif not a.no_damage:
        print(f"No damage model at {a.damage_model}; damage stage off.", flush=True)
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
        "Local demo; no camera frames are uploaded. q/Esc: quit; m: masks; d: detector only / full pipeline; x: damage stage on/off.",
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
                    conf=a.conf,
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
                predictions = inspector.predict(image)
                if damage_on:
                    add_damage_scores(damage, image, predictions)
            elapsed = time.perf_counter() - started
            durations.append(elapsed)
            shown = render_overlay(frame, predictions, show_masks and not detector_only)
            if damage_on and not detector_only:
                shown = render_damage(shown, predictions)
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
                f"{stage} | {len(predictions)} pads | conf {a.conf:.2f} | {elapsed*1000:.0f} ms",
                (10, 23),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.52,
                (245, 245, 245),
                1,
            )
            cv2.putText(
                shown,
                "Blue: pad  Orange: contact  Red: unlike good surface | q m d x",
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

