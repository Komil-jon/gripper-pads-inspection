"""Merge synthetic data and frozen real splits without training on held-out photos."""

from pathlib import Path
import argparse, collections, json, os, shutil


def copy_or_link(source, target):
    target.parent.mkdir(parents=True, exist_ok=True)
    try:
        os.link(source, target)
    except OSError:
        shutil.copy2(source, target)


def build(synthetic, real, output):
    if output.exists() and any(output.iterdir()):
        raise FileExistsError("Use a new empty output folder")
    output.mkdir(parents=True, exist_ok=True)
    images = []
    annotations = []
    used = set()
    for source, domain in [(synthetic, "synthetic"), (real, "real")]:
        coco = json.loads((source / "annotations_coco.json").read_text())
        for im in coco["images"]:
            if im["id"] in used:
                raise ValueError("Image IDs collide")
            used.add(im["id"])
            im = dict(im)
            im["domain"] = domain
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
    splits = collections.Counter(im["split"] for im in images)
    coco = {
        "info": {
            "description": "Synthetic v1 + real v1 draft, frozen splits; 28 October 2026",
            "real_annotation_status": "Assistant-drafted; not independently human audited",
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
        json.dumps({"images": len(images), "splits": dict(splits)}, indent=2)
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
    p.add_argument("--real", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    a = p.parse_args()
    build(a.synthetic, a.real, a.output)
