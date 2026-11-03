"""Draft real_v2 labels: assistant boxes -> MobileSAM body + U-Net contact (inside body)."""
import json, sys, hashlib, csv
from pathlib import Path
import numpy as np, cv2, torch
from PIL import Image

sys.path.insert(0, "/root/w/proj/src")
from gripper_cv.inference import PadInspector
from ultralytics import SAM

W = Path("/root/w")
SRC = W / "in/real_v2_work"
OUT = W / "real_v2"
exec(open(W / "labels_a.py").read())
idx = json.load(open(W / "index.json"))
for d in ["images", "all_components", "target_instances", "contact_instances", "metadata", "overlays"]:
    (OUT / d).mkdir(parents=True, exist_ok=True)
torch.set_num_threads(2)
sam = SAM("/root/w/mobile_sam.pt")
unet = PadInspector(str(W / "proj/weights/unet.pt"), device="cpu")
report = {}
for n, stem in enumerate(idx):
    if (OUT / "metadata" / f"{stem}.json").exists():
        continue
    im = Image.open(SRC / "images" / f"{stem}.jpg").convert("RGB")
    w, h = im.size
    objs = L[n]
    boxes = []
    for kind, b in objs:
        x1, y1, x2, y2 = b
        mx, my = 0.008 * w, 0.008 * h
        boxes.append([max(0, x1 * w / 1000 - mx), max(0, y1 * h / 1000 - my), min(w, x2 * w / 1000 + mx), min(h, y2 * h / 1000 + my)])
    allmap = np.zeros((h, w), np.uint8); target = allmap.copy(); contact = allmap.copy()
    meta_objs = []; flags = []
    if boxes:
        sm = sam.predict(im, bboxes=boxes, device="cpu", verbose=False)[0].masks.data.cpu().numpy().astype(bool)
        up = unet.predict(im, boxes=np.array(boxes))
    # place larger objects first? keep order; avoid overlap by first-come
    for k, ((kind, _), box) in enumerate(zip(objs, boxes), 1):
        m = sm[k - 1]
        x1, y1, x2, y2 = np.round(box).astype(int)
        region = np.zeros((h, w), bool); region[max(0, y1 - 30):y2 + 30, max(0, x1 - 30):x2 + 30] = True
        m = m & region
        cc, lab, st, _ = cv2.connectedComponentsWithStats(m.astype("uint8"), 8)
        if cc > 1:
            big = st[1:, cv2.CC_STAT_AREA].max()
            keep = [i for i in range(1, cc) if st[i, cv2.CC_STAT_AREA] >= max(500, 0.08 * big)]
            m = np.isin(lab, keep)
        m = cv2.morphologyEx(m.astype("uint8"), cv2.MORPH_CLOSE, np.ones((7, 7), np.uint8)).astype(bool)
        u_body = up[k - 1]["component"]; u_con = up[k - 1]["contact"]
        inter = (m & u_body).sum(); uni = (m | u_body).sum()
        iou = float(inter / uni) if uni else 0.0
        boxarea = (x2 - x1) * (y2 - y1)
        fill = float(m.sum() / boxarea) if boxarea else 0
        m = m & (allmap == 0)
        allmap[m] = k
        rec = {"instance_id": k, "kind": "target_fingertip" if kind == "t" else "hardware",
               "box_xyxy": [round(v, 1) for v in box], "sam_unet_body_iou": round(iou, 3), "body_box_fill": round(fill, 3)}
        if kind == "t":
            target[m] = k
            c = u_con & m
            if iou < 0.75 or c.sum() < 0.2 * m.sum():
                # U-Net unreliable here: approximate the face-up contact face by eroding the SAM body.
                r = max(3, int(0.04 * min(x2 - x1, y2 - y1)))
                c = cv2.erode(m.astype("uint8"), np.ones((2 * r + 1, 2 * r + 1), np.uint8)).astype(bool)
                rec["contact_source"] = "approximate_eroded_body"
                flags.append(f"pad {k}: contact face approximated (U-Net failed) - check edges")
            else:
                rec["contact_source"] = "unet_reviewed_v2"
            contact[c] = k
            rec["contact_pixels"] = int(c.sum())
        if fill < 0.25: flags.append(f"object {k}: body fills only {fill:.0%} of box")
        rec["body_pixels"] = int(m.sum())
        meta_objs.append(rec)
    for name, arr in [("all_components", allmap), ("target_instances", target), ("contact_instances", contact)]:
        Image.fromarray(arr).save(OUT / name / f"{stem}.png")
    (OUT / "images" / f"{stem}.jpg").write_bytes((SRC / "images" / f"{stem}.jpg").read_bytes())
    rgb = np.asarray(im).copy(); col = rgb.copy()
    col[target > 0] = (40, 160, 245); col[contact > 0] = (255, 130, 20); col[(allmap > 0) & (target == 0)] = (180, 70, 220)
    ov = Image.fromarray((0.5 * rgb + 0.5 * col).astype("uint8")); ov.thumbnail((600, 800)); ov.save(OUT / "overlays" / f"{stem}.jpg", quality=85)
    note = NOTES.get(n)
    reason = "; ".join(([note] if note else []) + flags) or None
    (OUT / "metadata" / f"{stem}.json").write_text(json.dumps({"scene_id": stem, "objects": meta_objs,
        "annotation_status": "assistant_drafted", "review_reason": reason, "view_index": n}, indent=2))
    report[stem] = reason
    print(n, stem, reason, flush=True)
