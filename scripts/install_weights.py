"""Copy a chosen pair of trained checkpoints into the shared project weights folder."""

from pathlib import Path
import argparse
import json
import shutil
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from gripper_cv.coordinates import atomic_json, file_sha256


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--detector", type=Path)
    parser.add_argument("--segmenter", type=Path)
    parser.add_argument("--run-dir", type=Path,
                        help="Extracted Colab run folder containing detector/best.pt and unet/best.pt")
    parser.add_argument("--name",
                        help="Install into weights/<name>/ (e.g. v3) and leave weights/detector.pt untouched")
    parser.add_argument("--conf", type=float, help="Recommended demo confidence to record")
    parser.add_argument(
        "--replace",
        action="store_true",
        help="Explicitly replace an installed checkpoint pair",
    )
    args = parser.parse_args()
    run_id = None
    if args.run_dir:
        args.detector = args.run_dir / "detector" / "best.pt"
        args.segmenter = args.run_dir / "unet" / "best.pt"
        ready = args.run_dir / "READY.json"
        if ready.is_file():
            data = json.loads(ready.read_text())
            run_id = data.get("run_id")
            if args.conf is None:
                args.conf = data.get("recommended_demo_confidence")
    if not (args.detector and args.segmenter):
        parser.error("Give --run-dir, or both --detector and --segmenter")
    root = Path(__file__).resolve().parents[1] / "weights"
    if args.name:
        if not args.name.replace("_", "").replace("-", "").isalnum():
            parser.error("--name may contain only letters, numbers, - and _")
        root = root / args.name
    pairs = [(args.detector, root / "detector.pt"), (args.segmenter, root / "unet.pt")]
    for source, target in pairs:
        if not source.is_file():
            parser.error(f"Input not found: {source}")
        if target.exists() and not args.replace:
            parser.error(f"{target} exists. Use --replace to switch model pairs.")
    root.mkdir(exist_ok=True)
    for source, target in pairs:
        if source.resolve() != target.resolve():
            shutil.copyfile(source, target)
    atomic_json(
        root / "installed_models.json",
        {
            "run_id": run_id,
            "recommended_demo_confidence": args.conf,
            "detector": {
                "source": str(args.detector),
                "sha256": file_sha256(root / "detector.pt"),
            },
            "segmenter": {
                "source": str(args.segmenter),
                "sha256": file_sha256(root / "unet.pt"),
            },
        },
    )
    print(json.dumps({"weights_folder": str(root), "ready": True}))


if __name__ == "__main__":
    main()
