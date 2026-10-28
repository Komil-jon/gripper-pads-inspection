"""Bitmap-preserving crops. Contact/body are overlapping binary channels."""

from pathlib import Path
import json
import numpy as np
from PIL import Image, ImageEnhance
import torch
from torch.utils.data import Dataset

MEAN = np.array([0.485, 0.456, 0.406], np.float32)
STD = np.array([0.229, 0.224, 0.225], np.float32)


def crop_bounds(box, width, height, margin=0.1):
    x1, y1, x2, y2 = map(float, box)
    dx = (x2 - x1) * margin
    dy = (y2 - y1) * margin
    return (
        max(0, int(np.floor(x1 - dx))),
        max(0, int(np.floor(y1 - dy))),
        min(width, int(np.ceil(x2 + dx))),
        min(height, int(np.ceil(y2 + dy))),
    )


def letterbox(image, masks=None, size=256):
    w, h = image.size
    ratio = size / max(w, h)
    nw = max(1, round(w * ratio))
    nh = max(1, round(h * ratio))
    left = (size - nw) // 2
    top = (size - nh) // 2
    canvas = Image.new("RGB", (size, size), (114, 114, 114))
    canvas.paste(image.resize((nw, nh), Image.Resampling.BILINEAR), (left, top))
    result = None
    if masks is not None:
        result = np.zeros((len(masks), size, size), np.float32)
        for i, m in enumerate(masks):
            result[i, top : top + nh, left : left + nw] = np.asarray(
                Image.fromarray(m.astype("uint8")).resize(
                    (nw, nh), Image.Resampling.NEAREST
                ),
                dtype=np.float32,
            )
    return (
        canvas,
        result,
        {"left": left, "top": top, "width": nw, "height": nh, "source_size": [w, h]},
    )


def image_tensor(image):
    a = np.asarray(image, dtype=np.float32) / 255.0
    a = (a - MEAN) / STD
    return torch.from_numpy(np.ascontiguousarray(a.transpose(2, 0, 1)))


def restore_probabilities(prob, mapping, bounds, full_size):
    x1, y1, x2, y2 = bounds
    out = np.zeros((len(prob), full_size[1], full_size[0]), np.float32)
    for i, channel in enumerate(prob):
        a = channel[
            mapping["top"] : mapping["top"] + mapping["height"],
            mapping["left"] : mapping["left"] + mapping["width"],
        ]
        resized = np.asarray(
            Image.fromarray(a.astype(np.float32)).resize(
                (x2 - x1, y2 - y1), Image.Resampling.BILINEAR
            )
        )
        out[i, y1:y2, x1:x2] = resized
    return out


class PadCropDataset(Dataset):
    def __init__(
        self,
        root,
        split="train",
        size=256,
        augment=False,
        margin=0.1,
        include_hardware=False,
        limit=None,
    ):
        self.root = Path(root)
        self.size = size
        self.augment = augment
        self.margin = margin
        self.records = []
        c = json.loads((self.root / "annotations_coco.json").read_text())
        images = {im["id"]: im for im in c["images"] if im.get("split") == split}
        used = {}
        for a in c["annotations"]:
            if a["category_id"] != 1 or a["image_id"] not in images:
                continue
            x, y, w, h = a["bbox"]
            im = images[a["image_id"]]
            self.records.append(
                dict(
                    image=im,
                    instance_id=a["instance_id"],
                    box=[x, y, x + w, y + h],
                    negative=False,
                )
            )
            used.setdefault(im["id"], set()).add(a["instance_id"])
        if include_hardware:
            for im in images.values():
                stem = Path(im["file_name"]).stem
                allmap = np.asarray(
                    Image.open(self.root / "all_components" / f"{stem}.png")
                )
                for iid in np.unique(allmap):
                    if iid == 0 or int(iid) in used.get(im["id"], set()):
                        continue
                    y, x = np.where(allmap == iid)
                    if len(x) >= 100:
                        self.records.append(
                            dict(
                                image=im,
                                instance_id=int(iid),
                                box=[
                                    int(x.min()),
                                    int(y.min()),
                                    int(x.max() + 1),
                                    int(y.max() + 1),
                                ],
                                negative=True,
                            )
                        )
        if limit:
            self.records = self.records[:limit]
        if not self.records:
            raise ValueError(f"No component crops for split {split}")

    def __len__(self):
        return len(self.records)

    def __getitem__(self, index):
        r = self.records[index]
        im = Image.open(self.root / r["image"]["file_name"]).convert("RGB")
        stem = Path(r["image"]["file_name"]).stem
        box = np.array(r["box"], float)
        if self.augment:
            bw, bh = box[2:] - box[:2]
            box += np.random.uniform(-0.04, 0.04, 4) * np.array([bw, bh, bw, bh])
        bounds = crop_bounds(box, *im.size, self.margin)
        x1, y1, x2, y2 = bounds
        if r["negative"]:
            masks = np.zeros((2, y2 - y1, x2 - x1), np.uint8)
        else:
            masks = np.stack(
                [
                    np.asarray(
                        Image.open(self.root / f"{name}_instances" / f"{stem}.png")
                    )[y1:y2, x1:x2]
                    == r["instance_id"]
                    for name in ["target", "contact"]
                ]
            ).astype("uint8")
        crop = im.crop(bounds)
        if self.augment:
            crop = ImageEnhance.Brightness(crop).enhance(
                float(np.random.uniform(0.85, 1.15))
            )
        crop, masks, _ = letterbox(crop, masks, self.size)
        if self.augment:
            image = np.asarray(crop)
            if np.random.random() < 0.5:
                image = image[:, ::-1]
                masks = masks[:, :, ::-1]
            if np.random.random() < 0.5:
                image = image[::-1]
                masks = masks[:, ::-1, :]
            k = np.random.randint(4)
            image = np.rot90(image, k)
            masks = np.rot90(masks, k, axes=(1, 2))
            crop = Image.fromarray(np.ascontiguousarray(image))
        return image_tensor(crop), torch.from_numpy(np.ascontiguousarray(masks))
