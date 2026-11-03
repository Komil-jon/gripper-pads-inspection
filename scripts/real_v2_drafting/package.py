"""Build editor/training-compatible COCO for real_v2 drafts, with a frozen train/val split."""
import json, hashlib, random, csv, collections
from pathlib import Path
import numpy as np
from PIL import Image

W = Path("/root/w"); OUT = W / "real_v2"; SRC = W / "in/real_v2_work"
idx = json.load(open(W / "index.json"))
manifest = {r["capture_id"]: r for r in csv.DictReader(open(SRC / "manifest.csv"))}

def rle(mask):
    flat = mask.astype("uint8").ravel(order="F")
    b = np.flatnonzero(np.diff(np.r_[0, flat, 0]))
    return {"size": list(mask.shape), "counts": np.diff(np.r_[0, b, len(flat)]).astype(int).tolist()}

# Stratified split by scene kind (materials) - ~20% validation. Same capture session throughout.
rng = random.Random(20261103)
groups = collections.defaultdict(list)
for s in idx:
    m = json.load(open(SRC / "metadata" / f"{s}.json"))
    mats = tuple(sorted({i["material"] for i in m["actual_items"]})) or ("none",)
    groups[mats].append(s)
val = set()
for k, v in sorted(groups.items()):
    v = sorted(v); rng.shuffle(v); val.update(v[: round(len(v) * 0.2)])

images, anns = [], []
for i, s in enumerate(idx, 1):
    meta = json.load(open(OUT / "metadata" / f"{s}.json"))
    src = json.load(open(SRC / "metadata" / f"{s}.json"))
    body = np.array(Image.open(OUT / "target_instances" / f"{s}.png"))
    con = np.array(Image.open(OUT / "contact_instances" / f"{s}.png"))
    h, w = body.shape
    split = "test_real_v2" if s in val else "train_real"
    images.append({"id": 20000 + i, "file_name": f"images/{s}.jpg", "width": w, "height": h, "split": split,
                   "domain": "real", "capture_session": src["session_id"], "task_id": src["task_id"],
                   "background": src["background"], "materials": [x["material"] for x in src["actual_items"]],
                   "capture_outcome_tag": src["outcome"], "annotation_status": "assistant_drafted",
                   "original": {"capture_id": s, "original_sha256": src["image_sha256"], "original_size": [3000, 4000],
                                "prepared_sha256": hashlib.sha256((OUT / "images" / f"{s}.jpg").read_bytes()).hexdigest()}})
    for o in meta["objects"]:
        if o["kind"] != "target_fingertip": continue
        for cat, mask in [(1, body == o["instance_id"]), (2, con == o["instance_id"])]:
            if not mask.any(): continue
            y, x = np.where(mask)
            anns.append({"id": len(anns) + 1, "image_id": 20000 + i, "instance_id": o["instance_id"], "category_id": cat,
                         "segmentation": rle(mask), "bbox": [int(x.min()), int(y.min()), int(x.max() - x.min() + 1), int(y.max() - y.min() + 1)],
                         "area": int(mask.sum()), "iscrowd": 0, "annotation_method": "assistant_box_MobileSAM_body_UNet_contact",
                         "independently_human_verified": False})
coco = {"info": {"description": "Real gripper photos batch 2 (Android guided capture, 2 Nov 2026), assistant-drafted labels, 3 Nov 2026",
                 "label_quality": "AI-assisted draft: assistant boxes, MobileSAM body masks, reviewed-v2 U-Net contact masks. Needs owner review.",
                 "contact_rule": "Visible confirmed CAD contact face only; do not infer hidden surfaces",
                 "split_scope": "Single capture session; ~20% held out as test_real_v2 (stratified by material mix), never used for training or checkpoint selection. Shares session, backgrounds and specimens with train, so it is not an independent final test."},
        "images": images, "annotations": anns,
        "categories": [{"id": 1, "name": "target_fingertip"}, {"id": 2, "name": "contact_surface"}]}
(OUT / "annotations_coco.json").write_text(json.dumps(coco, separators=(",", ":")))
for sp in ["train_real", "test_real_v2"]:
    (OUT / f"{sp}.txt").write_text("".join(im["file_name"] + "\n" for im in images if im["split"] == sp))
(OUT / "source_manifest.json").write_text(json.dumps({"source": "Gripper_capture_1793628638730", "captures": len(idx),
    "resize": "3000x4000 native -> 1536x2048 LANCZOS, quality 95 (same as real_v1)"}, indent=2))
c = collections.Counter(im["split"] for im in images)
print(dict(c), "annotations", len(anns), "bodies", sum(a["category_id"] == 1 for a in anns), "contacts", sum(a["category_id"] == 2 for a in anns))
