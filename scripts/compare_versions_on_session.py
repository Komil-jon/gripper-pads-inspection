"""Run every CV version (all three stages) on one session of photos, same settings.

For each version folder in weights/ (detector + U-Net + its own PatchCore and operating
threshold, exactly as Studio would load it) every photo is inspected at detector input
768 with the version's recommended confidence. Saves each inspection record, an
overlay, and a per-photo / per-version table. The expected content of each photo
(pads and condition) comes from the operator's capture list; photos marked "unknown"
are not scored and are reported as the models see them.

Without labelled masks, detection is scored by counts (one box per pad expected,
nothing on non-pad photos) and checked visually on the overlays; body/contact IoU needs
the label-editor review of these photos.
"""
import argparse
import csv
import json
from pathlib import Path
import sys
import time

import cv2
from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from gripper_cv.pipeline import InspectionPipeline  # noqa: E402

VERSIONS = ["synthetic_baseline", "reviewed_v2", "v3", "v4"]


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--images", type=Path, required=True)
    parser.add_argument("--plan", type=Path, required=True, help="JSON list: {photo, content, pads, condition}")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--imgsz", type=int, default=768)
    parser.add_argument("--device", default="auto")
    args = parser.parse_args()
    plan = {p["photo"]: p for p in json.loads(args.plan.read_text())}
    photos = sorted(args.images.glob("*.jpg"))
    images = {f: ImageOps.exif_transpose(Image.open(f)).convert("RGB") for f in photos}
    rows = []
    for version in VERSIONS:
        pipe = InspectionPipeline.from_args(model_dir=ROOT / "weights" / version, device=args.device, imgsz=args.imgsz)
        print(pipe.describe(), flush=True)
        folder = args.output / version
        (folder / "inspections").mkdir(parents=True, exist_ok=True)
        (folder / "overlays").mkdir(parents=True, exist_ok=True)
        pipe.inspect(images[photos[0]], {"source": "warm-up"})  # warm-up, not timed
        for f in photos:
            number = int(f.name[:2])
            started = time.perf_counter()
            record, overlay = pipe.inspect(images[f], {"source": "session_photo", "file": f.name})
            seconds = time.perf_counter() - started
            (folder / "inspections" / f"{f.stem}.json").write_text(json.dumps(record) + "\n")
            small = overlay
            scale = 1600 / max(small.shape[:2])
            small = cv2.resize(small, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
            cv2.imwrite(str(folder / "overlays" / f"{f.stem}.jpg"), small, [cv2.IMWRITE_JPEG_QUALITY, 85])
            expected = plan.get(number, {})
            objects = record["objects"]
            damage = [o.get("surface_damage") or {} for o in objects]
            rows.append({"photo": number, "file": f.name, "content": expected.get("content", ""),
                         "expected_pads": expected.get("pads"), "condition": expected.get("condition", ""),
                         "version": version, "detections": len(objects),
                         "scores": ";".join(f"{o['detection_score']:.3f}" for o in objects),
                         "body_area_px": ";".join(str(o["body"]["area_px"]) for o in objects),
                         "contact_area_px": ";".join(str((o.get("contact_surface") or {}).get("area_px", 0)) for o in objects),
                         "damage_status": ";".join(d.get("status", "") for d in damage),
                         "damage_score": ";".join("" if d.get("score") is None else f"{d['score']:.3f}" for d in damage),
                         "damage_threshold": next((f"{d['threshold']:.3f}" for d in damage if d.get("threshold")), ""),
                         "seconds": round(seconds, 3)})
            print(version, number, len(objects), rows[-1]["scores"], rows[-1]["damage_status"], flush=True)
    with (args.output / "per_photo.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()
