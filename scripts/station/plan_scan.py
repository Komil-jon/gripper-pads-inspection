"""Detect a stationary pad (or reuse inspection JSON), then save a scan plan."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))
from gripper_station.planning import plan_scan


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--record", type=Path, help="JSON from inspect_image.py, webcam save or inspection API")
    source.add_argument("--image", type=Path)
    source.add_argument("--camera", type=int)
    parser.add_argument("--config", type=Path, default=ROOT / "configs/station/fixed.example.json")
    parser.add_argument("--output", type=Path, default=ROOT / "outputs/station/plan.json")
    parser.add_argument("--model-dir", type=Path)
    parser.add_argument("--conf", type=float)
    parser.add_argument("--device", default="auto")
    args = parser.parse_args()
    if args.output.resolve() in [p.resolve() for p in (args.record, args.config, args.image) if p is not None]:
        parser.error("Output must differ from input files")
    if args.record:
        record = json.loads(args.record.read_text())
    else:
        from PIL import Image, ImageOps
        from gripper_cv.pipeline import InspectionPipeline
        from inspect_image import capture_frame, save_inspection
        if args.image:
            with Image.open(args.image) as opened:
                image = ImageOps.exif_transpose(opened).convert("RGB")
        else:
            image = capture_frame(args.camera)
            if image is None:
                print("Capture cancelled")
                return
        pipeline = InspectionPipeline.from_args(model_dir=args.model_dir, conf=args.conf,
                                                use_damage=False, device=args.device)
        print(pipeline.describe())
        record, _ = save_inspection(pipeline, image, args.output.with_name(args.output.stem + "_inspection.json"))
    try:
        plan = plan_scan(record, json.loads(args.config.read_text()))
    except (ValueError, KeyError) as error:
        parser.error(str(error))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(plan, indent=2, allow_nan=False) + "\n")
    g = plan["geometry"]
    print(f"Image leftmost {g['leftmost_xy_px']}; pad length along belt {g['length_along_belt_mm']:.3f} mm")
    print(f"Position {plan['position_move']['distance_mm']:.3f} mm; scan {plan['scan_move']['distance_mm']:.3f} mm at {plan['scan_move']['speed_mm_s']:.3f} mm/s")
    print(f"Nominal pitch {plan['nominal_spacing_mm']:.4f} mm; plan: {args.output}")
    print(f"Simulation-only calibration: {plan['simulation_only']}. No hardware commands sent; scanner backend is pending.")


if __name__ == "__main__":
    main()
