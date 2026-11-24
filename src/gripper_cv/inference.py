from pathlib import Path
import numpy as np, torch
from PIL import Image
from .data import crop_bounds, letterbox, image_tensor, restore_probabilities
from .model import build_model, choose_device
from .checkpoints import load_checkpoint


class PadInspector:
    def __init__(
        self, segmenter, detector=None, device="auto", threshold=0.5, conf=0.25, imgsz=768
    ):
        if type(imgsz) is not int or not 256 <= imgsz <= 2048 or imgsz % 32:
            raise ValueError('Detector input size must be an multiple of 32 from 256 to 2048')
        self.imgsz = imgsz
        self.device = choose_device(device)
        self.threshold = threshold
        self.conf = conf
        checkpoint = load_checkpoint(segmenter, self.device)
        self.model = build_model(False).to(self.device)
        self.model.load_state_dict(checkpoint["model"])
        self.model.eval()
        self.size = int(checkpoint.get("config", {}).get("size", 256))
        self.detector = None
        if detector:
            from ultralytics import YOLO

            self.detector = YOLO(str(detector))

    def predict(self, image, boxes=None):
        image = image.convert("RGB")
        if boxes is None:
            if self.detector is None:
                raise ValueError("Detector or explicit boxes required")
            result = self.detector.predict(
                source=image,
                device="0" if self.device.type == "cuda" else str(self.device),
                conf=self.conf,
                imgsz=self.imgsz,
                verbose=False,
                max_det=20,
            )[0]
            boxes = result.boxes.xyxy.cpu().numpy()
            confidences = result.boxes.conf.cpu().numpy()
        else:
            confidences = np.ones(len(boxes))
        predictions = []
        with torch.inference_mode():
            for box, confidence in zip(boxes, confidences):
                bounds = crop_bounds(box, *image.size, margin=0.1)
                if bounds[2] <= bounds[0] or bounds[3] <= bounds[1]:
                    continue
                crop, _, mapping = letterbox(image.crop(bounds), size=self.size)
                logits = self.model(image_tensor(crop).unsqueeze(0).to(self.device))
                probs = restore_probabilities(
                    logits.sigmoid()[0].cpu().numpy(), mapping, bounds, image.size
                )
                body = probs[0] >= self.threshold
                raw_contact = probs[1] >= self.threshold
                contact = raw_contact & body
                predictions.append(
                    {
                        "box": np.asarray(box).tolist(),
                        "score": float(confidence),
                        "component": body,
                        "contact": contact,
                        "raw_contact_outside_body_pixels": int(
                            (raw_contact & ~body).sum()
                        ),
                    }
                )
        return predictions


def instance_maps(predictions, size):
    width, height = size
    body = np.zeros((height, width), np.uint8)
    contact = body.copy()
    for iid, p in enumerate(sorted(predictions, key=lambda x: -x["score"]), 1):
        if iid > 255:
            break
        available = p["component"] & (body == 0)
        body[available] = iid
        contact[available & p["contact"]] = iid
    return body, contact
