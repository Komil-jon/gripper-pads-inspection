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
from gripper_cv.coordinates import atomic_json, file_sha256, make_record
from gripper_cv.inference import PadInspector
from webcam_demo import render_overlay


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
    started = time.perf_counter()
    predictions = inspector.predict(image)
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
    record["inference_seconds"] = elapsed
    atomic_json(args.output, record)
    print(f"{len(predictions)} detections; JSON: {args.output}; preview: {overlay}")
    print(
        "Image pixels only. Camera-to-scanner calibration is not implemented; review before using any proposed region."
    )


if __name__ == "__main__":
    main()
