"""Reproduce assistant-drafted real masks from prompted MobileSAM + contact polygons.
Requires review before research claims. Prompts use a 292 x 390 reference frame.
"""

from pathlib import Path
import argparse, json
import numpy as np
from PIL import Image, ImageDraw


def main():
    import cv2, torch
    from ultralytics import SAM

    p = argparse.ArgumentParser()
    p.add_argument("--images", type=Path, required=True)
    p.add_argument("--prompts", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--cache", type=Path, required=True)
    p.add_argument("--sam", default="mobile_sam.pt")
    a = p.parse_args()
    prompts = json.loads(a.prompts.read_text())
    a.cache.mkdir(parents=True, exist_ok=True)
    for name in [
        "images",
        "all_components",
        "target_instances",
        "contact_instances",
        "overlays",
        "metadata",
    ]:
        (a.output / name).mkdir(parents=True, exist_ok=True)
    torch.set_num_threads(4)
    model = SAM(a.sam)
    for stem, record in prompts.items():
        im = Image.open(a.images / f"{stem}.jpg").convert("RGB")
        w, h = im.size
        boxes = np.array([r["box"] for r in record["instances"]], float).reshape(
            -1, 4
        ) * [w / 292, h / 390, w / 292, h / 390]
        cached = a.cache / f"{stem}.npz"
        if cached.exists():
            masks = np.load(cached)["masks"]
        elif len(boxes):
            result = model.predict(
                im, bboxes=boxes.tolist(), device="cpu", verbose=False
            )[0]
            masks = result.masks.data.cpu().numpy().astype(bool)
            assert len(masks) == len(boxes)
            np.savez_compressed(cached, masks=masks)
        else:
            masks = np.zeros((0, h, w), bool)
        allmap = np.zeros((h, w), np.uint8)
        target = np.zeros_like(allmap)
        contact = np.zeros_like(allmap)
        objects = []
        for k, (rec, mask) in enumerate(zip(record["instances"], masks), 1):
            x1, y1, x2, y2 = np.round(boxes[k - 1]).astype(int)
            region = np.zeros((h, w), bool)
            region[
                max(0, y1 - 32) : min(h, y2 + 33), max(0, x1 - 32) : min(w, x2 + 33)
            ] = True
            mask = mask & region
            cc, labels, stats, _ = cv2.connectedComponentsWithStats(
                mask.astype("uint8"), 8
            )
            if cc > 1:
                largest = 1 + int(stats[1:, cv2.CC_STAT_AREA].argmax())
                keep = np.where(
                    stats[:, cv2.CC_STAT_AREA]
                    >= max(500, stats[largest, cv2.CC_STAT_AREA] * 0.08)
                )[0]
                keep = keep[keep != 0]
                mask = np.isin(labels, keep)
            mask = mask & (allmap == 0)
            allmap[mask] = k
            if rec["kind"] == "target_fingertip":
                target[mask] = k
            pm = Image.new("L", (w, h))
            poly = rec["contact_polygon"]
            if len(poly) >= 3:
                ImageDraw.Draw(pm).polygon(
                    [(round(x * w / 292), round(y * h / 390)) for x, y in poly], fill=1
                )
            cm = np.array(pm).astype(bool) & mask
            if rec["kind"] == "target_fingertip":
                contact[cm] = k
            objects.append(
                {
                    "instance_id": k,
                    **rec,
                    "body_pixels": int(mask.sum()),
                    "contact_pixels": int(cm.sum()),
                }
            )
        for name, arr in [
            ("all_components", allmap),
            ("target_instances", target),
            ("contact_instances", contact),
        ]:
            Image.fromarray(arr).save(a.output / name / f"{stem}.png")
        # Preserve the prepared JPEG bytes exactly, rather than recompressing again.
        import shutil

        shutil.copy2(a.images / f"{stem}.jpg", a.output / "images" / f"{stem}.jpg")
        rgb = np.asarray(im).copy()
        colour = rgb.copy()
        colour[target > 0] = (40, 160, 245)
        colour[contact > 0] = (255, 130, 20)
        colour[(allmap > 0) & (target == 0)] = (180, 70, 220)
        overlay = Image.fromarray((0.55 * rgb + 0.45 * colour).astype("uint8"))
        overlay.thumbnail((768, 1024))
        overlay.save(a.output / "overlays" / f"{stem}.jpg", quality=90)
        (a.output / "metadata" / f"{stem}.json").write_text(
            json.dumps(
                {
                    "scene_id": stem,
                    "objects": objects,
                    "annotation_status": record["annotation_status"],
                    "review_reason": record["review_reason"],
                },
                indent=2,
            )
        )
        print(stem, "complete", flush=True)


if __name__ == "__main__":
    main()
