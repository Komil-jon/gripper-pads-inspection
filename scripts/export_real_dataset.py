"""Validate drafted real masks and create a frozen, group-aware COCO split."""

from pathlib import Path
import argparse, collections, hashlib, json
import numpy as np
from PIL import Image

TEST = {3, 12, 13, 19, 25, 27, 33, 47, 49, 50, 51, 52, 58, 59, 69, 71, 72}
VAL = {5, 7, 8, 28, 30, 34, 39, 61, 64, 65, 68, 73, 78, 83}
FAMILIES = [
    [3, 19, 27],
    [12, 13, 47, 49, 50, 51, 52],
    [25, 59],
    [33, 69],
    [71, 72],
    [5, 8, 73, 78, 83],
    [7, 39],
    [28, 30, 34, 61, 64, 65, 68],
    [1, 16, 17, 18, 24, 31, 62],
    [2, 60],
    [4, 43],
    [6, 81],
    [9, 15, 53],
    [10, 36, 70, 97],
    [11, 48],
    [14, 20, 54, 55, 95, 96, 98],
    [21, 87, 88, 89, 90, 91, 92, 93, 94],
    [22, 56, 57, 99, 100],
    [23, 35, 42, 45],
    [26, 29, 32, 63, 66, 67],
    [37, 38, 40, 41],
    [44, 46],
    [74, 76, 80],
    [75, 85],
    [77, 79, 84],
    [82, 86],
    [58],
]


def rle(mask):
    flat = mask.astype("uint8").ravel(order="F")
    boundaries = np.flatnonzero(np.diff(np.r_[0, flat, 0]))
    runs = np.diff(np.r_[0, boundaries, len(flat)])
    # Start with the background run, even when its length is zero.
    return {"size": list(mask.shape), "counts": runs.astype(int).tolist()}


def annotation(mask, image_id, instance_id, category_id, ann_id):
    y, x = np.where(mask)
    return {
        "id": ann_id,
        "image_id": image_id,
        "instance_id": instance_id,
        "category_id": category_id,
        "segmentation": rle(mask),
        "bbox": [
            int(x.min()),
            int(y.min()),
            int(x.max() - x.min() + 1),
            int(y.max() - y.min() + 1),
        ],
        "area": len(x),
        "iscrowd": 0,
        "annotation_method": "assistant_polygon_and_prompted_MobileSAM",
        "independently_human_verified": False,
    }


def export(root, manifest_path):
    source = json.loads(manifest_path.read_text())
    original = {Path(x["file_name"]).stem: x for x in source["images"]}
    group = {i: f"layout_{k:02d}" for k, f in enumerate(FAMILIES, 1) for i in f}
    assert set(group) == set(range(1, 101)) and sum(map(len, FAMILIES)) == 100
    images = []
    annotations = []
    stats = collections.Counter()
    splits = collections.Counter()
    hashes = set()
    family_splits = collections.defaultdict(set)
    for i in range(1, 101):
        stem = f"real_{i:04d}"
        meta = json.loads((root / "metadata" / f"{stem}.json").read_text())
        image_path = root / "images" / f"{stem}.jpg"
        digest = hashlib.sha256(image_path.read_bytes()).hexdigest()
        assert digest == original[stem]["prepared_sha256"]
        assert digest not in hashes
        hashes.add(digest)
        with Image.open(image_path) as image:
            w, h = image.size
            image.load()
        allmap = np.array(Image.open(root / "all_components" / f"{stem}.png"))
        body = np.array(Image.open(root / "target_instances" / f"{stem}.png"))
        contact = np.array(Image.open(root / "contact_instances" / f"{stem}.png"))
        assert allmap.shape == body.shape == contact.shape == (h, w)
        assert not np.any((contact > 0) & (contact != body))
        assert not np.any((body > 0) & (body != allmap))
        review = meta["annotation_status"] == "needs_manual_correction"
        split = (
            "review_only"
            if review
            else (
                "test_real" if i in TEST else ("val_real" if i in VAL else "train_real")
            )
        )
        splits[split] += 1
        if not review:
            family_splits[group[i]].add(split)
        images.append(
            {
                "id": 10000 + i,
                "file_name": f"images/{stem}.jpg",
                "width": w,
                "height": h,
                "split": split,
                "domain": "real",
                "layout_group": group[i],
                "annotation_status": meta["annotation_status"],
                "original": original[stem],
            }
        )
        for o in meta["objects"]:
            iid = o["instance_id"]
            mask = body == iid
            stats["components"] += 1
            if o["kind"] != "target_fingertip":
                stats["hardware"] += 1
                assert not mask.any()
                continue
            stats["target_instances"] += 1
            if not mask.any():
                raise ValueError(f"Empty target annotation: {stem}:{iid}")
            annotations.append(
                annotation(mask, 10000 + i, iid, 1, len(annotations) + 1)
            )
            cm = contact == iid
            if cm.any():
                stats["visible_contact_instances"] += 1
                annotations.append(
                    annotation(cm, 10000 + i, iid, 2, len(annotations) + 1)
                )
            else:
                stats["not_visible_contact_instances"] += 1
            # Verify the bitmap/RLE round trip exactly.
            for an in annotations[-2:]:
                if an["image_id"] != 10000 + i or an["instance_id"] != iid:
                    continue
                runs = an["segmentation"]["counts"]
                assert sum(runs) == w * h
                recovered = (
                    np.repeat(np.arange(len(runs)) % 2, runs)
                    .reshape((h, w), order="F")
                    .astype(bool)
                )
                expected = mask if an["category_id"] == 1 else cm
                assert np.array_equal(recovered, expected)
        stats["zero_target_images"] += not body.any()
    assert all(
        len(x) == 1 for x in family_splits.values()
    ), "A layout family spans train/validation/test"
    info = {
        "description": "Real gripper photographs with assistant-drafted labels; 28 October 2026",
        "label_quality": "AI-assisted draft; no independent human audit yet",
        "contact_rule": "Visible confirmed CAD contact face only; do not infer hidden surfaces",
        "split_scope": "Grouped by manually assigned conservative layout families. Same session, backgrounds and physical specimens recur; this does not measure unseen-specimen/material generalisation.",
        "review_only": "Excluded from training, validation and scored test sets",
        "source_archive_sha256": source["source_sha256"],
    }
    coco = {
        "info": info,
        "images": images,
        "annotations": annotations,
        "categories": [
            {"id": 1, "name": "target_fingertip"},
            {"id": 2, "name": "contact_surface"},
        ],
    }
    (root / "annotations_coco.json").write_text(json.dumps(coco, separators=(",", ":")))
    report = {
        "images": 100,
        "resolution": [1536, 2048],
        "splits": dict(splits),
        "counts": dict(stats),
        "checks": {
            "all_images_match_prepared_source_hashes": True,
            "all_instance_masks_nested": True,
            "all_rle_round_trips_exact": True,
            "no_exact_duplicate_prepared_images": True,
            "no_eligible_layout_group_crosses_splits": True,
        },
        "independently_human_verified": False,
        "limitations": info,
    }
    (root / "validation_report.json").write_text(json.dumps(report, indent=2))
    (root / "source_manifest.json").write_text(manifest_path.read_text())
    for split in splits:
        (root / f"{split}.txt").write_text(
            "".join(im["file_name"] + "\n" for im in images if im["split"] == split)
        )
    print(json.dumps(report, indent=2))
    return report


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--dataset", type=Path, required=True)
    p.add_argument("--source-manifest", type=Path, required=True)
    a = p.parse_args()
    export(a.dataset, a.source_manifest)
