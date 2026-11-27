"""Full-resolution per-instance scoring. Synthetic scores are diagnostic only."""

from pathlib import Path
import sys, argparse, json, collections

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import numpy as np
from PIL import Image, ImageOps
from gripper_cv.inference import PadInspector
from gripper_cv.metrics import box_iou, counts, scores


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--dataset", type=Path, required=True)
    p.add_argument("--split", default="test_synthetic")
    p.add_argument("--detector", type=Path)
    p.add_argument("--segmenter", type=Path, required=True)
    p.add_argument("--oracle-boxes", action="store_true")
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--device", default="auto")
    p.add_argument("--conf", type=float, default=0.25)
    p.add_argument("--limit", type=int)
    a = p.parse_args()
    if not a.oracle_boxes and not a.detector:
        p.error("--detector is required unless --oracle-boxes is used")
    data = json.loads((a.dataset / "annotations_coco.json").read_text())
    anns = collections.defaultdict(list)
    for an in data["annotations"]:
        if an["category_id"] == 1:
            anns[an["image_id"]].append(an)
    images = [im for im in data["images"] if im.get("split") == a.split]
    if a.limit:
        images = images[: a.limit]
    if not images:
        raise ValueError("No images for selected split")
    model = PadInspector(a.segmenter, a.detector, a.device, conf=a.conf)
    body_counts = np.zeros(3, np.int64)
    contact_counts = body_counts.copy()
    tp = fp = fn = 0
    rows = []
    hidden = hidden_fp = 0
    negative_images = negative_with_detections = 0
    for index, im in enumerate(images, 1):
        before_body = body_counts.copy()
        before_contact = contact_counts.copy()
        image = ImageOps.exif_transpose(Image.open(a.dataset / im["file_name"])).convert("RGB")  # phone originals carry a rotation tag
        stem = Path(im["file_name"]).stem
        gt = anns[im["id"]]
        gtboxes = [
            [
                an["bbox"][0],
                an["bbox"][1],
                an["bbox"][0] + an["bbox"][2],
                an["bbox"][1] + an["bbox"][3],
            ]
            for an in gt
        ]
        pred = model.predict(image, gtboxes if a.oracle_boxes else None)
        gbody = np.asarray(Image.open(a.dataset / "target_instances" / f"{stem}.png"))
        gcontact = np.asarray(
            Image.open(a.dataset / "contact_instances" / f"{stem}.png")
        )
        used_p = set()
        used_g = set()
        matches = []
        candidates = sorted(
            [
                (box_iou(pr["box"], bb), i, j)
                for i, pr in enumerate(pred)
                for j, bb in enumerate(gtboxes)
            ],
            reverse=True,
        )
        for iou, i, j in candidates:
            if iou < 0.5 or i in used_p or j in used_g:
                continue
            used_p.add(i)
            used_g.add(j)
            matches.append((i, j))
        tp += len(matches)
        fp += len(pred) - len(matches)
        fn += len(gt) - len(matches)
        if not gt:
            negative_images += 1
            negative_with_detections += bool(pred)
        for i, j in matches:
            iid = gt[j]["instance_id"]
            body_counts += counts(pred[i]["component"], gbody == iid)
            contact_counts += counts(pred[i]["contact"], gcontact == iid)
            if not (gcontact == iid).any():
                hidden += 1
                hidden_fp += bool(pred[i]["contact"].any())
        for j, an in enumerate(gt):
            if j not in used_g:
                body_counts[2] += int((gbody == an["instance_id"]).sum())
                contact_counts[2] += int((gcontact == an["instance_id"]).sum())
        for i, pr in enumerate(pred):
            if i not in used_p:
                body_counts[1] += int(pr["component"].sum())
                contact_counts[1] += int(pr["contact"].sum())
        rows.append(
            {
                "image": im["file_name"],
                "gt_count": len(gt),
                "pred_count": len(pred),
                "matched": len(matches),
                "component_counts_tp_fp_fn": (body_counts - before_body).tolist(),
                "contact_counts_tp_fp_fn": (contact_counts - before_contact).tolist(),
            }
        )
        print(f"Evaluated {index}/{len(images)}: {stem}", flush=True)
    result = {
        "split": a.split,
        "annotation_provenance": data.get("info", {}),
        "mode": "oracle_boxes" if a.oracle_boxes else "detected_boxes",
        "image_count": len(images),
        "detection_at_confidence": a.conf,
        "matching_box_iou": 0.5,
        "detections": {
            "tp": tp,
            "fp": fp,
            "fn": fn,
            "precision": tp / (tp + fp) if tp + fp else None,
            "recall": tp / (tp + fn) if tp + fn else None,
        },
        "component": scores(body_counts),
        "contact": scores(contact_counts),
        "matched_hidden_contact_instances": hidden,
        "matched_hidden_contact_instances_with_false_contact": hidden_fp,
        "negative_images": negative_images,
        "negative_images_with_detections": negative_with_detections,
        "images": rows,
        "note": "Per-instance pixel totals include missed-GT FN and unmatched-prediction FP. Synthetic split is diagnostic, not a real-world accuracy result. This thresholded detection score is not AP.",
    }
    a.output.parent.mkdir(parents=True, exist_ok=True)
    a.output.write_text(json.dumps(result, indent=2))
    print(json.dumps({k: v for k, v in result.items() if k != "images"}, indent=2))


if __name__ == "__main__":
    main()
