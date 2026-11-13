"""Fit a planar mapping and validate it on separate measured check points."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from gripper_station.calibration import calibrate


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--points", type=Path, required=True)
    parser.add_argument("--config", type=Path, required=True, help="Base station configuration")
    parser.add_argument("--max-error-mm", type=float, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.resolve() in (args.points.resolve(), args.config.resolve()):
        parser.error("Write calibration to a new output file")
    config = json.loads(args.config.read_text())
    config["camera"] = calibrate(json.loads(args.points.read_text()), args.max_error_mm)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(config, indent=2, allow_nan=False) + "\n")
    print(f"Camera mapping saved: {args.output}; independent max error {config['camera']['check_max_error_mm']:.3f} mm")
    print("Belt calibration and physical positioning repeatability still need measurement.")


if __name__ == "__main__":
    main()
