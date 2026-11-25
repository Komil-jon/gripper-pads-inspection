"""Merge synthetic data and frozen real splits without training on held-out photos."""

from pathlib import Path
import argparse, collections, json, os, shutil, copy


def copy_or_link(source, target):
    target.parent.mkdir(parents=True, exist_ok=True)
    try:
        os.link(source, target)
    except OSError:
        shutil.copy2(source, target)


def build(synthetic, real, output, real_train_repeat=1, split_aliases=None):
    """split_aliases maps a real split name to another (e.g. val_real_v3 -> val_real) to pool validation photos."""
    split_aliases = dict(split_aliases or {})
    reals = real if isinstance(real, (list, tuple)) else [real]
    if not 1 <= real_train_repeat <= 10:
        raise ValueError("real_train_repeat must be in 1..10")
    if output.exists() and any(output.iterdir()):
        raise FileExistsError("Use a new empty output folder")
    output.mkdir(parents=True, exist_ok=True)
    images = []
    annotations = []
    used = set()
    real_info = {"annotation_status": [], "source_info": []}
    for source, domain in [(synthetic, "synthetic"), *[(r, "real") for r in reals]]:
        coco = json.loads((source / "annotations_coco.json").read_text())
        if domain == "real":
            approved = all(im.get("annotation_status") == "approved" for im in coco["images"])
            real_info["annotation_status"].append("Owner manually reviewed/corrected" if approved else "Draft/partially reviewed")
            real_info["source_info"].append(coco.get("info", {}))
        for im in coco["images"]:
            if im["id"] in used:
                raise ValueError("Image IDs collide")
            used.add(im["id"])
            im = dict(im)
            im["domain"] = domain
            if domain == "real":
                im["split"] = split_aliases.get(im["split"], im["split"])
            if domain == "real" and im["split"] == "train_real":
                im["split"] = "train"
            stem = Path(im["file_name"]).stem
            for rel in [
                im["file_name"],
                *[
                    f"{kind}/{stem}.png"
                    for kind in [
                        "all_components",
                        "target_instances",
                        "contact_instances",
                    ]
                ],
            ]:
                copy_or_link(source / rel, output / rel)
            images.append(im)
        for an in coco["annotations"]:
            an = dict(an)
            an["id"] = len(annotations) + 1
            annotations.append(an)
    if len(reals) == 1:  # keep the single-dataset report format unchanged
        real_info = {k: v[0] for k, v in real_info.items()}
    # Extra aliases are training exposures, never extra independent photographs.
    originals = [im for im in images if im["domain"] == "real" and im["split"] == "train"]
    by_image = collections.defaultdict(list)
    for an in annotations:
        by_image[an["image_id"]].append(an)
    next_image_id = max(used) + 1
    for repeat in range(2, real_train_repeat + 1):
        for original in originals:
            im = copy.deepcopy(original)
            oldstem = Path(im["file_name"]).stem
            stem = f"{oldstem}__repeat_{repeat}"
            im.update(id=next_image_id, source_image_id=original["id"], repeat_index=repeat,
                      file_name=f"images/{stem}.jpg")
            next_image_id += 1
            for before, after in [(original["file_name"], im["file_name"]), *[(f"{kind}/{oldstem}.png", f"{kind}/{stem}.png") for kind in ["all_components", "target_instances", "contact_instances"]]]:
                copy_or_link(output / before, output / after)
            images.append(im)
            for original_ann in by_image[original["id"]]:
                an = copy.deepcopy(original_ann)
                an.update(id=len(annotations)+1, image_id=im["id"])
                annotations.append(an)
    splits = collections.Counter(im["split"] for im in images)
    coco = {
        "info": {
            "description": "Synthetic v1 + real labels; frozen splits preserved",
            "real_annotation_status": real_info["annotation_status"],
            "real_source_info": real_info["source_info"],
            "real_train_repeat": real_train_repeat,
            "unique_real_training_images": len(originals),
            "training": "Synthetic train plus real train only. val_real selects adapted checkpoints; test_real is held out.",
            "limits": "Same capture session and reused physical specimens; no unseen-specimen/material accuracy claim.",
        },
        "images": images,
        "annotations": annotations,
        "categories": [
            {"id": 1, "name": "target_fingertip"},
            {"id": 2, "name": "contact_surface"},
        ],
    }
    (output / "annotations_coco.json").write_text(
        json.dumps(coco, separators=(",", ":"))
    )
    (output / "dataset_report.json").write_text(
        json.dumps({"images_including_training_aliases": len(images), "splits": dict(splits), "real_train_repeat": real_train_repeat, "unique_real_training_images": len(originals)}, indent=2)
    )
    for split in splits:
        (output / f"{split}.txt").write_text(
            "".join(im["file_name"] + "\n" for im in images if im["split"] == split)
        )
    assert not any(
        im["domain"] == "real"
        and im["annotation_status"] == "needs_manual_correction"
        and im["split"] == "train"
        for im in images
    )
    print(dict(splits))
    return coco


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--synthetic", type=Path, required=True)
    p.add_argument("--real", type=Path, nargs="+", required=True, help="One or more real datasets (e.g. real_v1 reviewed and real_v2 reviewed)")
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--real-train-repeat", type=int, default=1)
    p.add_argument("--split-alias", action="append", default=[], metavar="OLD=NEW",
                   help="Rename a real split while merging, e.g. val_real_v3=val_real to pool validation photos")
    a = p.parse_args()
    aliases = dict(item.split("=", 1) for item in a.split_alias)
    build(a.synthetic, a.real, a.output, a.real_train_repeat, aliases)
