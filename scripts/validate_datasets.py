"""Validate all committed image/COCO/ID-mask datasets and their SHA-256 inventories."""

import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image

from validate_reviewed_dataset import decode_rle

ROOT = Path(__file__).resolve().parents[1]
DATASETS = {
    "synthetic_v1": {"images": 600, "reviewed": False,
                     "splits": {"train": 480, "val_synthetic": 60, "test_synthetic": 60}},
    "real_v1_reviewed": {"images": 100, "reviewed": True,
                         "splits": {"train_real": 56, "val_real": 14, "test_real": 17, "review_only": 13}},
    "real_v2_reviewed": {"images": 98, "reviewed": True,
                         "splits": {"train_real": 77, "test_real_v2": 21}},
    "real_v3_reviewed": {"images": 87, "reviewed": True,
                         "splits": {"train_real": 78, "val_real_v3": 9}},
}
EXTRAS = {
    "synthetic_source_assets": "assets",
    "annotation_history": "data/annotation_history",
    "real_v1_review_edits": "data/real_v1_review_edits",
    "real_v2_review_edits": "data/real_v2_review_edits",
    "real_v2_collection": "data/collection/real_v2",
    "real_v3_review_edits": "data/real_v3_review_edits",
    "real_v3_drafts": "data/real_v3",
}


def sha256(path):
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def inventory(folder):
    return [{"path": p.relative_to(folder).as_posix(), "bytes": p.stat().st_size,
             "sha256": sha256(p)} for p in sorted(folder.rglob("*")) if p.is_file()]


def require(condition, message):
    if not condition:
        raise ValueError(message)


def validate_dataset(folder, expected):
    coco = json.loads((folder / "annotations_coco.json").read_text())
    images = {i["id"]: i for i in coco["images"]}
    require(len(images) == len(coco["images"]) == expected["images"], f"{folder}: image count/IDs")
    require(dict(Counter(i["split"] for i in images.values())) == expected["splits"], f"{folder}: changed frozen splits")
    grouped, annotation_ids, hashes = defaultdict(list), set(), set()
    for ann in coco["annotations"]:
        require(ann["id"] not in annotation_ids, "Duplicate annotation ID")
        annotation_ids.add(ann["id"])
        require(ann["image_id"] in images and ann["category_id"] in (1, 2), "Unknown image/category")
        grouped[ann["image_id"]].append(ann)
    for image in images.values():
        photo_path = folder / image["file_name"]
        require(photo_path.resolve().is_relative_to(folder.resolve()), "Unsafe image path")
        digest = sha256(photo_path)
        require(digest not in hashes, f"Duplicate image bytes: {photo_path}")
        hashes.add(digest)
        original_hash = image.get("original", {}).get("prepared_sha256")
        if original_hash:
            require(digest == original_hash, f"Original image changed: {photo_path}")
        if expected["reviewed"]:
            require(image.get("annotation_status") == "approved" and image.get("human_reviewed") is True,
                    f"Unapproved image: {photo_path}")
        with Image.open(photo_path) as photo:
            photo.load()
            require(photo.size == (image["width"], image["height"]), f"Image dimensions: {photo_path}")
        stem = photo_path.stem
        maps = {}
        for kind in ("all_components", "target_instances", "contact_instances"):
            with Image.open(folder / kind / f"{stem}.png") as mask:
                require(mask.mode == "L", f"Expected 8-bit ID mask: {stem}/{kind}")
                maps[kind] = np.array(mask)
            require(maps[kind].shape == (image["height"], image["width"]), f"Mask dimensions: {stem}/{kind}")
        allmap, body, contact = (maps[k] for k in ("all_components", "target_instances", "contact_instances"))
        require(not np.any((body > 0) & (body != allmap)), f"Body not inside component: {stem}")
        require(not np.any((contact > 0) & (contact != body)), f"Contact not inside body: {stem}")
        meta = json.loads((folder / "metadata" / f"{stem}.json").read_text())
        objects = meta["objects"]
        ids = [o["instance_id"] for o in objects]
        require(len(ids) == len(set(ids)) and set(np.unique(allmap)) <= {0, *ids}, f"Invalid instance IDs: {stem}")
        targets = {o["instance_id"] for o in objects if o.get("kind") == "target_fingertip" or o.get("target") is True}
        require(np.array_equal(body, np.where(np.isin(allmap, list(targets)), allmap, 0)), f"Wrong target IDs: {stem}")
        if expected["reviewed"]:
            require(all(o.get("reviewed") is True for o in objects), f"Unchecked object: {stem}")
        seen = set()
        for ann in grouped[image["id"]]:
            key = (ann["category_id"], ann["instance_id"])
            require(key not in seen, f"Duplicate object/category: {stem}")
            seen.add(key)
            predicted = (body if ann["category_id"] == 1 else contact) == ann["instance_id"]
            require(np.array_equal(decode_rle(ann["segmentation"]), predicted), f"COCO/PNG mismatch: {stem}")
            y, x = np.nonzero(predicted)
            require(len(x) > 0, f"Empty annotation: {stem}")
            require(ann["area"] == int(predicted.sum()), f"Wrong annotation area: {stem}")
            require(ann["bbox"] == [int(x.min()), int(y.min()), int(x.max()-x.min()+1), int(y.max()-y.min()+1)],
                    f"Wrong annotation bounding box: {stem}")
            if expected["reviewed"]:
                require(ann.get("independently_human_verified") is True, f"Unchecked annotation: {stem}")
        for category, mask in ((1, body), (2, contact)):
            require(all((category, int(i)) in seen for i in np.unique(mask) if i), f"Mask missing COCO annotation: {stem}")
    names = {i["file_name"] for i in images.values()}
    require({p.relative_to(folder).as_posix() for p in (folder / "images").iterdir() if p.is_file()} == names,
            f"Unindexed/missing images: {folder}")
    for split in expected["splits"]:
        lines = (folder / f"{split}.txt").read_text().splitlines()
        require(len(lines) == len(set(lines)) and set(lines) == {i["file_name"] for i in images.values() if i["split"] == split},
                f"Split list mismatch: {folder}/{split}.txt")
    return {"path": folder.relative_to(ROOT).as_posix(), "images": len(images),
            "annotations": len(coco["annotations"]), "splits": expected["splits"],
            "owner_reviewed": expected["reviewed"], "coco_sha256": sha256(folder / "annotations_coco.json")}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write-manifests", action="store_true", help="Explicitly regenerate inventories after intentional dataset changes")
    parser.add_argument("--datasets-only", action="store_true",
                        help="Check the training datasets and their inventories only (e.g. in the Colab bundle without supporting folders)")
    args = parser.parse_args()
    if args.datasets_only and args.write_manifests:
        parser.error("--datasets-only cannot rewrite manifests")
    catalog = {"schema_version": 1, "assembled_on": "15 November 2026", "datasets": {}, "supporting_data": {}}
    manifests = ROOT / "data/manifests"
    for name, expected in DATASETS.items():
        folder = ROOT / "data" / name
        result = validate_dataset(folder, expected)
        catalog["datasets"][name] = result
        print(f"{name}: {result['images']} images, {result['annotations']} exact COCO/mask annotations verified", flush=True)
    extras = {} if args.datasets_only else EXTRAS
    for name, relative in {**{k: v["path"] for k, v in catalog["datasets"].items()}, **extras}.items():
        files = inventory(ROOT / relative)
        require(bool(files), f"Missing files: {relative}")
        require(all(f["bytes"] < 100 * 1024**2 for f in files), f"File exceeds regular GitHub file limit: {relative}")
        snapshot = {"root": relative, "files": files}
        manifest_path = manifests / f"{name}.json"
        if args.write_manifests:
            manifests.mkdir(parents=True, exist_ok=True)
            manifest_path.write_text(json.dumps(snapshot, indent=2) + "\n")
        else:
            require(snapshot == json.loads(manifest_path.read_text()), f"SHA-256 inventory changed: {relative}")
        entry = {"path": relative, "file_count": len(files), "bytes": sum(f["bytes"] for f in files),
                 "manifest": manifest_path.relative_to(ROOT).as_posix()}
        if name in catalog["datasets"]:
            catalog["datasets"][name].update(entry)
        else:
            catalog["supporting_data"][name] = entry
    catalog["total_dataset_images"] = sum(d["images"] for d in catalog["datasets"].values())
    catalog_path = ROOT / "data/dataset_catalog.json"
    if args.write_manifests:
        catalog_path.write_text(json.dumps(catalog, indent=2) + "\n")
    elif args.datasets_only:
        print("Supporting-data inventories and the catalog were not checked (--datasets-only).")
    else:
        require(catalog == json.loads(catalog_path.read_text()), "Dataset catalog changed")
    scope = "datasets" if args.datasets_only else "datasets and supporting-data inventories"
    print(f"Verified {catalog['total_dataset_images']} images across all {scope}.")


if __name__ == "__main__":
    main()
