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
    parser.add_argument("--damage", type=Path, help="Also copy a stage-3 damage.pt into the folder")
    parser.add_argument("--activate", nargs="?", const=True, metavar="NAME",
                        help="Make this folder the default for webcam/JSON/API. "
                             "Alone (--activate v3) it only switches to an installed folder.")
    parser.add_argument(
        "--replace",
        action="store_true",
        help="Explicitly replace an installed checkpoint pair",
    )
    args = parser.parse_args()
    root_weights = Path(__file__).resolve().parents[1] / "weights"
    if isinstance(args.activate, str) and not (args.run_dir or args.detector or args.damage):
        folder = root_weights / args.activate if args.activate not in (".", "root") else root_weights
        if not ((folder / "detector.pt").is_file() and (folder / "unet.pt").is_file()):
            parser.error(f"No installed model pair in {folder}")
        atomic_json(root_weights / "active.json", {"model_dir": "." if folder == root_weights else args.activate})
        print(json.dumps({"active_model_dir": str(folder)}))
        return
    if args.damage and not (args.run_dir or args.detector):
        target = (root_weights / args.name) if args.name else root_weights
        if not target.is_dir():
            parser.error(f"{target} does not exist; install the model pair first")
        shutil.copyfile(args.damage, target / "damage.pt")
        print(json.dumps({"damage_model": str(target / "damage.pt")}))
        return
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
        if target.exists() and not args.replace and file_sha256(target) != file_sha256(source):
            parser.error(f"{target} exists. Use --replace to switch model pairs.")
    root.mkdir(parents=True, exist_ok=True)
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
    if args.damage:
        shutil.copyfile(args.damage, root / "damage.pt")
    if args.activate:
        atomic_json(root_weights / "active.json", {"model_dir": args.name or "."})
    print(json.dumps({"weights_folder": str(root), "ready": True, "active": bool(args.activate)}))


if __name__ == "__main__":
    main()
