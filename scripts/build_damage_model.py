"""Build the stage-3 surface-damage (PatchCore) model from UNDAMAGED pads only.

Sources (combine freely):
  --dataset DIR   reviewed real export (annotations_coco.json + contact_instances/);
                  uses the labelled contact masks of the chosen splits.
  --images DIR    folders of photos/webcam frames of undamaged pads; contact
                  surfaces come from the installed detector + U-Net.

A fraction of images is held out of the memory bank and scored to set a
provisional, good-only threshold. Replace it with evaluate_damage.py
--set-threshold once scratched/cracked prints have been photographed.
"""

from pathlib import Path
import argparse
import json
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import numpy as np
from PIL import Image, ImageOps

IMAGE_SUFFIXES = {".jpg", ".jpeg", ".png", ".bmp", ".tif", ".tiff"}


def add_pipeline_args(parser):
    parser.add_argument("--detector", type=Path, default=Path("weights/detector.pt"))
    parser.add_argument("--segmenter", type=Path, default=Path("weights/unet.pt"))
    parser.add_argument("--model-dir", type=Path,
                        help="Extracted Colab run or weights folder with both models")
    parser.add_argument("--conf", type=float, default=0.5,
                        help="Pad detector confidence used to find surfaces")
    parser.add_argument("--device", default="auto")


def load_pipeline(args, parser):
    from gripper_cv.inference import PadInspector
    from gripper_cv.model_selection import pair_from_directory

    if args.model_dir:
        try:
            args.detector, args.segmenter = pair_from_directory(args.model_dir)
        except ValueError as error:
            parser.error(str(error))
    for path in (args.detector, args.segmenter):
        if not path.is_file():
            parser.error(f"Missing model {path}. See docs/local-project.md.")
    return PadInspector(args.segmenter, args.detector, args.device, conf=args.conf)


def list_images(folders):
    files = []
    for folder in folders:
        folder = Path(folder)
        if not folder.is_dir():
            raise ValueError(f"Not a folder: {folder}")
        files += sorted(
            p for p in folder.rglob("*")
            if p.suffix.lower() in IMAGE_SUFFIXES and not p.name.startswith(".")
            # inspect_image.py writes *_overlay.jpg next to each *_source.png
            and not p.stem.endswith("_overlay")
        )
    return files


def open_upright(path):
    with Image.open(path) as opened:
        return ImageOps.exif_transpose(opened).convert("RGB")


EXCLUDED_DAMAGED = []


def dataset_surfaces(root, splits, min_pixels):
    """Yield (image key, PIL image, full-size contact mask) from a reviewed export."""
    root = Path(root)
    coco = json.loads((root / "annotations_coco.json").read_text())
    images = {}
    for im in coco["images"]:
        if im.get("split") not in splits:
            continue
        meta_path = root / "metadata" / f"{Path(im['file_name']).stem}.json"
        condition = im.get("condition") or (json.loads(meta_path.read_text()).get("condition") if meta_path.is_file() else None)
        if condition == "damaged":  # the memory bank must only hold undamaged surfaces
            EXCLUDED_DAMAGED.append(f"dataset:{im['file_name']}")
            continue
        images[im["id"]] = im
    by_image = {}
    for a in coco["annotations"]:
        if a["category_id"] == 1 and a["image_id"] in images:
            by_image.setdefault(a["image_id"], []).append(a["instance_id"])
    for image_id, instances in sorted(by_image.items()):
        im = images[image_id]
        stem = Path(im["file_name"]).stem
        contact = np.asarray(Image.open(root / "contact_instances" / f"{stem}.png"))
        image = Image.open(root / im["file_name"]).convert("RGB")
        for iid in instances:
            mask = contact == iid
            if mask.sum() >= min_pixels:
                yield f"dataset:{im['file_name']}", image, mask


def predicted_surfaces(inspector, files, min_pixels):
    for path in files:
        image = open_upright(path)
        for p in inspector.predict(image):
            if p["contact"].sum() >= min_pixels:
                yield f"images:{path}", image, p["contact"]


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--dataset", type=Path, action="append", default=[],
                        help="Reviewed real export folder (repeatable, e.g. real_v1 and real_v2)")
    parser.add_argument("--splits", nargs="+",
                        default=["train", "val", "train_real", "val_real"],
                        help="Dataset splits to use (test splits are kept out by default)")
    parser.add_argument("--images", type=Path, action="append", default=[],
                        help="Folder of undamaged-pad photos (repeatable)")
    add_pipeline_args(parser)
    parser.add_argument("--output", type=Path, default=Path("weights/damage.pt"))
    parser.add_argument("--material", default="all",
                        help="Label stored with the model, e.g. PLA, grey_resin, flex50A")
    parser.add_argument("--backbone", default="wide_resnet50_2",
                        choices=["wide_resnet50_2", "resnet18"])
    parser.add_argument("--size", type=int, default=256)
    parser.add_argument("--coreset", type=float, default=0.1)
    parser.add_argument("--max-patches", type=int, default=200_000,
                        help="Random cap on patches before coreset selection (raise it for --size 512; 0 = no cap)")
    parser.add_argument("--holdout", type=float, default=0.2,
                        help="Fraction of images held out to set the provisional threshold")
    parser.add_argument("--min-contact-px", type=int, default=400)
    parser.add_argument("--no-rotations", action="store_true")
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--threads", type=int, default=4)
    parser.add_argument("--replace", action="store_true")
    parser.add_argument("--no-pretrained", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args()
    if not args.dataset and not args.images:
        parser.error("Give --dataset and/or at least one --images folder of undamaged pads")
    if args.output.exists() and not args.replace:
        parser.error(f"{args.output} exists. Use --replace or another --output.")

    import torch
    from gripper_cv.anomaly import SurfaceDamageModel, surface_crop
    from gripper_cv.model import choose_device

    torch.set_num_threads(args.threads)
    sources = []
    for dataset in args.dataset:
        sources.append(dataset_surfaces(dataset, set(args.splits), args.min_contact_px))
    inspector = None
    if args.images:
        inspector = load_pipeline(args, parser)
        sources.append(predicted_surfaces(inspector, list_images(args.images),
                                          args.min_contact_px))

    by_key = {}
    for source in sources:
        for key, image, mask in source:
            prepared = surface_crop(image, mask, args.size)
            if prepared is not None:
                crop, crop_mask, _, _ = prepared
                by_key.setdefault(key, []).append((crop, crop_mask))
    keys = sorted(by_key)
    if not keys:
        parser.error("No contact surfaces found. Check the inputs and --min-contact-px.")
    rng = np.random.default_rng(args.seed)
    order = list(rng.permutation(len(keys)))
    held = max(1, int(round(len(keys) * args.holdout))) if len(keys) >= 5 and args.holdout > 0 else 0
    held_keys = {keys[i] for i in order[:held]}
    fit = [s for k in keys if k not in held_keys for s in by_key[k]]
    holdout = [s for k in sorted(held_keys) for s in by_key[k]]
    print(f"{len(keys)} images, {len(fit)} surfaces for the memory bank, "
          f"{len(holdout)} held-out surfaces for the provisional threshold", flush=True)

    device = choose_device(args.device)
    model = SurfaceDamageModel(args.backbone, device, args.size,
                               pretrained=not args.no_pretrained)
    rotations = (0,) if args.no_rotations else (0, 1, 2, 3)
    model.fit(fit, args.coreset, max_patches=args.max_patches or 10**12, rotations=rotations, seed=args.seed,
              progress=lambda n: print(f"\r  embedded {n}/{len(fit)}", end="", flush=True))
    print(flush=True)
    held_scores = [s for s in (model.score_crop(c, m)[0] for c, m in holdout) if s is not None]
    if held_scores:
        model.threshold = float(max(held_scores))
        source = ("provisional: highest score among held-out UNDAMAGED surfaces; "
                  "replace with evaluate_damage.py --set-threshold")
    else:
        fit_scores = [s for s in (model.score_crop(c, m)[0] for c, m in fit[:50]) if s is not None]
        model.threshold = float(max(fit_scores)) * 1.5 if fit_scores else None
        source = ("placeholder: 1.5 x highest in-bank score (too few images to hold out); "
                  "replace with evaluate_damage.py --set-threshold")
    model.info.update({
        "material": args.material,
        "dataset": [str(d) for d in args.dataset] or None,
        "dataset_splits": args.splits if args.dataset else None,
        "image_folders": [str(p) for p in args.images],
        "fit_images": len(keys) - len(held_keys),
        "heldout_images": sorted(held_keys),
        "heldout_good_scores": held_scores,
        "threshold_source": source,
        "assumption": "All input pads were undamaged when photographed.",
        "excluded_known_damaged": list(EXCLUDED_DAMAGED),
        "pretrained_backbone": not args.no_pretrained,
    })
    if inspector is not None:
        from gripper_cv.coordinates import file_sha256
        model.info["detector_sha256"] = file_sha256(args.detector)
        model.info["segmenter_sha256"] = file_sha256(args.segmenter)
    model.save(args.output)
    print(json.dumps({k: model.info[k] for k in (
        "material", "fit_crops", "memory_patches", "fit_images")} | {
        "threshold": model.threshold, "threshold_source": source,
        "output": str(args.output)}, indent=2))


if __name__ == "__main__":
    main()
