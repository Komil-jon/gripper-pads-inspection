"""Label-editor dataset for a photo session, with drafts from one CV version.

Images are saved upright at full resolution (the phone stores them sideways with an
EXIF rotation), so labels share the pixel grid the models used. Draft body and contact
masks come from that version's saved inspection records (compare_versions_on_session.py,
detector confidence >= --conf); photos where it found nothing start empty. Every object
is a draft for the owner to correct: drafts from one model make agreeing with that model
the easy path, so each outline must be checked, and missed pads drawn.
The editor's split column shows the expected content (intact / damaged / none / unknown).
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from gripper_station.field_review import decode_mask  # noqa: E402


def rle(mask):
    flat = mask.astype("uint8").ravel(order="F")
    edges = np.flatnonzero(np.diff(np.r_[0, flat, 0]))
    return {"size": list(mask.shape), "counts": np.diff(np.r_[0, edges, len(flat)]).astype(int).tolist()}


def bbox(mask):
    ys, xs = np.nonzero(mask)
    return [int(xs.min()), int(ys.min()), int(xs.max() - xs.min() + 1), int(ys.max() - ys.min() + 1)]


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--images", type=Path, required=True)
    parser.add_argument("--plan", type=Path, required=True)
    parser.add_argument("--inspections", type=Path, required=True, help="results/<session>/<version>/inspections")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--conf", type=float, default=0.75)
    args = parser.parse_args()
    plan = {p["photo"]: p for p in json.loads(args.plan.read_text())["photos"]}
    for sub in ("images", "metadata", "all_components", "contact_instances"):
        (args.output / sub).mkdir(parents=True, exist_ok=True)
    images, annotations = [], []
    for image_id, path in enumerate(sorted(args.images.glob("*.jpg")), 1):
        number = int(path.name[:2])
        entry = plan[number]
        stem = f"photo_{number:02d}_" + ("-".join(entry["pad_ids"]) or ("nonpad" if entry["pads"] == 0 else "unknown"))
        upright = ImageOps.exif_transpose(Image.open(path)).convert("RGB")
        upright.save(args.output / "images" / f"{stem}.jpg", quality=95)
        width, height = upright.size
        record = json.loads((args.inspections / f"{path.stem}.json").read_text())
        if [record["image"]["width_px"], record["image"]["height_px"]] != [width, height]:
            raise SystemExit(f"{path.name}: inspection size differs from the upright image")
        bodies = np.zeros((height, width), np.uint8)
        contacts = np.zeros((height, width), np.uint8)
        objects = []
        for instance, obj in enumerate([o for o in record["objects"] if o["detection_score"] >= args.conf], 1):
            body = decode_mask(obj["body"]["mask_rle"], [width, height]).astype(bool)
            contact = decode_mask(obj["contact_surface"]["mask_rle"], [width, height]).astype(bool) if obj.get("contact_surface", {}).get("area_px") else np.zeros_like(body)
            bodies[body] = instance
            contacts[contact & body] = instance
            for category, mask in ((1, body), (2, contact & body)):
                if mask.any():
                    annotations.append({"id": len(annotations) + 1, "image_id": image_id, "instance_id": instance,
                                        "category_id": category, "segmentation": rle(mask), "iscrowd": 0,
                                        "bbox": bbox(mask), "area": int(mask.sum()),
                                        "annotation_method": f"draft_model_{args.inspections.parent.name}",
                                        "independently_human_verified": False})
            objects.append({"instance_id": instance, "kind": "target_fingertip", "draft_detection_score": obj["detection_score"]})
        Image.fromarray(bodies, "L").save(args.output / "all_components" / f"{stem}.png")
        Image.fromarray(contacts, "L").save(args.output / "contact_instances" / f"{stem}.png")
        expected = entry["pads"]
        hint = ("No pad expected: delete any outline." if expected == 0 else
                "Content withheld by the operator: label pads if there are any." if expected is None else
                f"{expected} pad(s) expected ({', '.join(entry['pad_ids'])}); " +
                ("draw the missing pad(s)." if len(objects) < expected else "check every outline.") +
                " Contact face = the visible face that touches the gripper, inside the body.")
        digest = hashlib.sha256((args.output / "images" / f"{stem}.jpg").read_bytes()).hexdigest()
        (args.output / "metadata" / f"{stem}.json").write_text(json.dumps({
            "scene_id": stem, "photo": number, "original_file": path.name, "content": entry["content"],
            "pad_ids": entry["pad_ids"], "materials": entry["materials"], "condition": entry["condition"],
            "objects": objects, "review_reason": f"Photo {number}: {entry['content']}. DRAFT from "
            f"{args.inspections.parent.name}. {hint}", "image_sha256": digest}, indent=1) + "\n")
        images.append({"id": image_id, "file_name": f"images/{stem}.jpg", "width": width, "height": height,
                       "split": entry["condition"], "image_sha256": digest})
        print(stem, len(objects), "draft object(s)")
    coco = {"info": {"description": "Station CV session 26 Nov 2026 - label review",
                     "label_quality": f"Unreviewed drafts from {args.inspections.parent.name} predictions; "
                                      "\"split\" holds the expected content."},
            "images": images, "annotations": annotations,
            "categories": [{"id": 1, "name": "pad_body"}, {"id": 2, "name": "contact_surface"}]}
    (args.output / "annotations_coco.json").write_text(json.dumps(coco) + "\n")


if __name__ == "__main__":
    main()
