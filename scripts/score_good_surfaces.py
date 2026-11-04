"""Score labelled UNDAMAGED contact surfaces with a damage model (false-alarm check).

Uses the reviewed labels' contact masks, so stages 1-2 are not involved. Useful
before any damaged photos exist: every surface here is assumed undamaged, so any
score above the threshold is a false alarm.
"""

from pathlib import Path
import argparse, json, sys
import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--dataset", type=Path, action="append", required=True)
    p.add_argument("--splits", nargs="+", required=True)
    p.add_argument("--damage-model", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--device", default="auto")
    p.add_argument("--overlays", type=int, default=12, help="Save this many heatmap overlays")
    p.add_argument("--min-contact-px", type=int, default=400)
    a = p.parse_args()

    from gripper_cv.anomaly import SurfaceDamageModel
    from gripper_cv.model import choose_device

    model = SurfaceDamageModel.load(a.damage_model, choose_device(a.device))
    a.output.mkdir(parents=True, exist_ok=True)
    rows = []
    for root in a.dataset:
        coco = json.loads((root / "annotations_coco.json").read_text())
        images = {im["id"]: im for im in coco["images"] if im.get("split") in a.splits}
        for ann in coco["annotations"]:
            if ann["category_id"] != 1 or ann["image_id"] not in images:
                continue
            im = images[ann["image_id"]]
            stem = Path(im["file_name"]).stem
            mask = np.asarray(Image.open(root / "contact_instances" / f"{stem}.png")) == ann["instance_id"]
            if mask.sum() < a.min_contact_px:
                continue
            image = Image.open(root / im["file_name"]).convert("RGB")
            result = model.score_surface(image, mask)
            if result is None:
                continue
            rows.append({"dataset": root.name, "split": im["split"], "image": im["file_name"],
                         "instance_id": ann["instance_id"], "materials": im.get("materials"),
                         "score": result["score"],
                         "normalised": result["score"] / model.threshold if model.threshold else None})
            if len(rows) <= a.overlays:
                rgb = np.asarray(image).astype(float)
                heat = result["heatmap"]
                level = np.clip(heat / (model.threshold or heat.max() or 1), 0, 1.5) / 1.5
                rgb[..., 0] = np.maximum(rgb[..., 0], 255 * level)
                out = Image.fromarray(rgb.clip(0, 255).astype("uint8"))
                out.thumbnail((768, 1024))
                out.save(a.output / f"{len(rows):02d}_{stem}_{ann['instance_id']}.jpg", quality=88)
    flagged = [r for r in rows if model.threshold and r["score"] > model.threshold]
    summary = {
        "surfaces": len(rows),
        "threshold": model.threshold,
        "false_alarms": len(flagged),
        "false_alarm_rate": len(flagged) / len(rows) if rows else None,
        "score_percentiles": {q: float(np.percentile([r["score"] for r in rows], q)) for q in (50, 90, 95, 99, 100)} if rows else None,
        "assumption": "Every surface scored here was undamaged; flagged = false alarm.",
        "rows": rows,
    }
    (a.output / "good_surfaces_summary.json").write_text(json.dumps(summary, indent=2))
    print(json.dumps({k: v for k, v in summary.items() if k != "rows"}, indent=2))


if __name__ == "__main__":
    main()
