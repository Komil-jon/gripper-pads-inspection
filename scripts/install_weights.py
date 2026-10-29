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
    parser.add_argument("--detector", required=True, type=Path)
    parser.add_argument("--segmenter", required=True, type=Path)
    parser.add_argument(
        "--replace",
        action="store_true",
        help="Explicitly replace an installed checkpoint pair",
    )
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1] / "weights"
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
