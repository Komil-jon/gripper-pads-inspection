"""Inspect one photo or one camera frame with all three stages; write JSON + pictures.

Writes, next to --output:
  <name>.json                       the inspection record (references the pictures)
  <name>_<id>_source.png            the exact frame the coordinates refer to
  <name>_<id>_overlay.jpg           boxes, contact surfaces and damage heat
"""

from pathlib import Path
import argparse
import platform
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import cv2
from PIL import Image, ImageOps
from gripper_cv.coordinates import atomic_json, file_sha256
from gripper_cv.pipeline import InspectionPipeline, damage_record, render_damage, render_overlay  # noqa: F401 (re-exported)


def capture_frame(index):
    backend = cv2.CAP_AVFOUNDATION if platform.system() == "Darwin" else cv2.CAP_ANY
    capture = cv2.VideoCapture(index, backend)
    if not capture.isOpened():
        capture.release()
        raise RuntimeError("Cannot open camera. Allow Camera access for Terminal/Python, or try --camera 1.")
    print("Keep the object stationary. Space: capture the shown frame; q/Esc: cancel.", flush=True)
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


def add_model_args(parser):
    parser.add_argument("--model-dir", type=Path,
                        help="Model folder (default: weights/active.json, else weights/)")
    parser.add_argument("--detector", type=Path)
    parser.add_argument("--segmenter", type=Path)
    parser.add_argument("--conf", type=float,
                        help="Detector confidence (default: the model's recommended value)")
    parser.add_argument("--damage-model", type=Path,
                        help="Stage-3 model (default: damage.pt in the model folder, else weights/damage.pt)")
    parser.add_argument("--no-damage", action="store_true", help="Run stages 1-2 only")
    parser.add_argument("--device", default="auto")
    parser.add_argument("--threads", type=int, default=4)


def build_pipeline(args, parser):
    import torch

    if args.conf is not None and not 0 <= args.conf <= 1:
        parser.error("--conf must be in [0, 1]")
    torch.set_num_threads(args.threads)
    try:
        pipeline = InspectionPipeline.from_args(
            args.model_dir, args.detector, args.segmenter, args.damage_model, args.conf,
            not args.no_damage, args.device)
    except ValueError as error:
        parser.error(f"{error} See docs/local-project.md.")
    print(pipeline.describe(), flush=True)
    return pipeline


def save_inspection(pipeline, image, output, source_info=None):
    """Write source PNG, overlay JPG and the JSON record; return (record, overlay path)."""
    import uuid

    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    inspection_id = uuid.uuid4().hex
    # Unique sidecars keep an older JSON tied to its own frame. No resizing:
    # coordinates refer to this PNG.
    prefix = f"{output.stem}_{inspection_id}"
    saved = output.parent / f"{prefix}_source.png"
    overlay_path = output.parent / f"{prefix}_overlay.jpg"
    image.save(saved)
    source = {"inspection_id": inspection_id, "file": saved.name, "sha256": file_sha256(saved),
              "overlay_file": overlay_path.name, **(source_info or {})}
    record, overlay = pipeline.inspect(image, source)
    if not cv2.imwrite(str(overlay_path), overlay):
        raise RuntimeError("Cannot write preview image")
    atomic_json(output, record)
    return record, overlay_path


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--image", type=Path)
    source.add_argument("--camera", type=int)
    parser.add_argument("--output", type=Path, default=Path("outputs/inspection.json"))
    add_model_args(parser)
    args = parser.parse_args()
    if args.image:
        with Image.open(args.image) as opened:
            image = ImageOps.exif_transpose(opened).convert("RGB")
    else:
        image = capture_frame(args.camera)
        if image is None:
            print("Cancelled; no inspection written.")
            return
    pipeline = build_pipeline(args, parser)
    record, overlay_path = save_inspection(
        pipeline, image, args.output,
        {"input_file": args.image.name if args.image else None, "camera_index": args.camera})
    s = record["summary"]
    print(f"{s['pads']} pads, verdict {s['verdict']} ({s['surfaces_flagged']} flagged); "
          f"JSON: {args.output}; picture: {overlay_path}")
    print("Image pixels only. Camera-to-scanner calibration is not implemented; review before using any proposed region.")


if __name__ == "__main__":
    main()
