"""Derive one-class YOLO *detection* boxes, preserving original mask truth."""

import argparse, json, shutil
from pathlib import Path

SPLITS = {"train": "train", "val_synthetic": "val", "test_synthetic": "test"}


def rows_for_image(annotations, width, height):
    rows = []
    for a in annotations:
        if a["category_id"] != 1:
            continue  # Never double-count the nested contact mask.
        x, y, w, h = a["bbox"]
        if w <= 0 or h <= 0 or x < 0 or y < 0 or x + w > width or y + h > height:
            raise ValueError("Invalid component bounding box")
        vals = ((x + w / 2) / width, (y + h / 2) / height, w / width, h / height)
        rows.append("0 " + " ".join(f"{v:.8f}" for v in vals))
    return rows


def prepare(
    dataset,
    out,
    copy_images=False,
    train_split="train",
    val_split="val_synthetic",
    test_split="test_synthetic",
):
    splits = {train_split: "train", val_split: "val", test_split: "test"}
    if len(splits) != 3:
        raise ValueError("Train, validation and test splits must differ")
    dataset = dataset.resolve()
    out = out.resolve()
    c = json.loads((dataset / "annotations_coco.json").read_text())
    byimage = {}
    for ann in c["annotations"]:
        byimage.setdefault(ann["image_id"], []).append(ann)
    counts = {
        k: {"images": 0, "objects": 0, "negative_images": 0} for k in splits.values()
    }
    for im in c["images"]:
        if im["split"] not in splits:
            continue
        split = splits[im["split"]]
        src = dataset / im["file_name"]
        dst = out / "images" / split / src.name
        label = out / "labels" / split / (src.stem + ".txt")
        dst.parent.mkdir(parents=True, exist_ok=True)
        label.parent.mkdir(parents=True, exist_ok=True)
        if not src.is_file():
            raise FileNotFoundError(src)
        if dst.exists() or dst.is_symlink():
            if not (dst.is_symlink() and dst.resolve() == src):
                raise FileExistsError(f"Refusing to overwrite {dst}")
        elif copy_images:
            shutil.copy2(src, dst)
        else:
            dst.symlink_to(src)
        rows = rows_for_image(byimage.get(im["id"], []), im["width"], im["height"])
        label.write_text("\n".join(rows) + ("\n" if rows else ""))
        counts[split]["images"] += 1
        counts[split]["objects"] += len(rows)
        counts[split]["negative_images"] += not rows
    out.mkdir(parents=True, exist_ok=True)
    (out / "pads.yaml").write_text(
        "path: "
        + json.dumps(str(out))
        + "\ntrain: images/train\nval: images/val\ntest: images/test\nnames:\n  0: target_fingertip\n"
    )
    (out / "conversion_report.json").write_text(json.dumps(counts, indent=2))
    return counts


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--dataset", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--copy-images", action="store_true")
    p.add_argument("--train-split", default="train")
    p.add_argument("--val-split", default="val_synthetic")
    p.add_argument("--test-split", default="test_synthetic")
    a = p.parse_args()
    print(
        json.dumps(
            prepare(
                a.dataset,
                a.output,
                a.copy_images,
                a.train_split,
                a.val_split,
                a.test_split,
            ),
            indent=2,
        )
    )
