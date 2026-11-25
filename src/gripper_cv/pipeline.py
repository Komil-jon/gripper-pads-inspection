"""One three-stage inspection pipeline shared by the webcam demo, still-image JSON
export and the local HTTP API.

Stage 1  detector (YOLO)            -> pad boxes
Stage 2  U-Net                      -> pad body + contact-surface masks
Stage 3  PatchCore damage (optional) -> per-surface anomaly score + heatmap

Model files are resolved in this order: explicit paths > --model-dir >
weights/active.json (written by ``install_weights.py --activate NAME``) >
weights/detector.pt + weights/unet.pt. The damage model is the explicit path,
else ``damage.pt`` in the chosen model folder, else ``weights/damage.pt``.
"""

from dataclasses import dataclass, field
from pathlib import Path
import base64
import json
import time
import uuid

import cv2
import numpy as np

from .coordinates import file_sha256, make_record, mask_geometry
from .model_selection import pair_from_directory

PROJECT = Path(__file__).resolve().parents[2]
WEIGHTS = PROJECT / "weights"
DAMAGE_LIMITATION = (
    "surface_damage scores dissimilarity to stored undamaged surfaces; it is not a "
    "crack/scratch classification, probability or severity."
)


# ---------------------------------------------------------------------------
# Model resolution
# ---------------------------------------------------------------------------
@dataclass
class ModelChoice:
    detector: Path
    segmenter: Path
    damage: Path | None
    conf: float
    folder: Path
    run_id: str | None = None
    notes: list = field(default_factory=list)


def _manifest(folder):
    path = Path(folder) / "installed_models.json"
    try:
        return json.loads(path.read_text()) if path.is_file() else {}
    except (OSError, ValueError):
        return {}


def active_model_dir(weights=WEIGHTS):
    """Folder named in weights/active.json, else the weights root."""
    marker = Path(weights) / "active.json"
    if marker.is_file():
        try:
            name = json.loads(marker.read_text())["model_dir"]
            folder = (Path(weights) / name).resolve()
            if folder.is_dir():
                return folder
        except (OSError, ValueError, KeyError, TypeError):
            pass
    return Path(weights).resolve()


def resolve_models(model_dir=None, detector=None, segmenter=None, damage=None,
                   conf=None, use_damage=True, weights=WEIGHTS):
    weights = Path(weights)
    notes = []
    folder = Path(model_dir).expanduser().resolve() if model_dir else active_model_dir(weights)
    if detector and segmenter:
        pair = (Path(detector), Path(segmenter))
        folder = Path(detector).resolve().parent
    else:
        pair = pair_from_directory(folder)
        if detector:
            pair = (Path(detector), pair[1])
        if segmenter:
            pair = (pair[0], Path(segmenter))
    manifest = _manifest(folder)
    if conf is None:
        conf = manifest.get("recommended_demo_confidence")
        if conf is None:
            conf = 0.5
            notes.append("No recommended confidence recorded; using 0.5.")
    damage_path = None
    if use_damage:
        candidates = [Path(damage)] if damage else [folder / "damage.pt", weights / "damage.pt"]
        damage_path = next((p for p in candidates if p.is_file()), None)
        if damage and damage_path is None:
            raise ValueError(f"Damage model not found: {damage}")
        if damage_path is None:
            notes.append("No damage model found; stage 3 is off. Put damage.pt in weights/.")
    return ModelChoice(pair[0], pair[1], damage_path, float(conf), folder,
                       manifest.get("run_id"), notes)


# ---------------------------------------------------------------------------
# Drawing
# ---------------------------------------------------------------------------
def _text_scale(image):
    """Readable labels on both 960 px webcam frames and 12 MP stills."""
    return max(0.55, max(image.shape[:2]) / 1400)


HEAT_RANGE = (0.6, 1.1)  # PatchCore score / threshold shown from dark (0.6) to bright (1.1); 1.0 = threshold


def render_overlay(frame, predictions, show_masks=True):
    """Boxes and masks. Pads with a damage result get outlines only: render_damage
    paints their contact face with the heat map, so no tint is mixed into it."""
    from .inference import instance_maps

    out = frame.copy()
    k = _text_scale(out)
    thick = max(2, round(2 * k / 0.55))
    if show_masks:
        plain = [p for p in predictions if not p.get("damage")]
        if plain:
            body, contact = instance_maps(plain, (frame.shape[1], frame.shape[0]))
            foreground = body > 0
            out[foreground] = (0.6 * out[foreground] + 0.4 * np.array([245, 170, 20])).astype("uint8")
            foreground = contact > 0
            out[foreground] = (0.4 * out[foreground] + 0.6 * np.array([25, 130, 255])).astype("uint8")
        for p in predictions:
            if p.get("damage"):
                contours, _ = cv2.findContours(np.asarray(p["component"], np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
                cv2.drawContours(out, contours, -1, (245, 170, 20), max(1, thick // 2))
    for index, p in enumerate(predictions, 1):
        x1, y1, x2, y2 = np.round(p["box"]).astype(int)
        cv2.rectangle(out, (x1, y1), (x2, y2), (245, 170, 20), thick)
        org = (max(0, x1), max(round(30 * k), y1 - round(10 * k)))
        text = f"#{index} pad {p['score']:.2f}"
        cv2.putText(out, text, org, cv2.FONT_HERSHEY_SIMPLEX, k, (0, 0, 0), thick + 2)
        cv2.putText(out, text, org, cv2.FONT_HERSHEY_SIMPLEX, k, (245, 220, 40), thick)
    return out


def _heat_legend(out, k):
    """Small colour key: PatchCore score relative to the threshold."""
    h, w = out.shape[:2]
    bar_w, bar_h = round(220 * k), round(14 * k)
    x0, y0 = round(12 * k), h - round(46 * k)
    if x0 + bar_w + round(20 * k) > w or y0 - round(30 * k) < 0:
        return  # frame too small for a readable key
    ramp = (255 * (0.12 + 0.88 * np.linspace(0, 1, bar_w))).astype(np.uint8)[None, :].repeat(bar_h, 0)
    colours = cv2.applyColorMap(ramp, cv2.COLORMAP_INFERNO)
    pad = round(6 * k)
    cv2.rectangle(out, (x0 - pad, y0 - round(26 * k)), (x0 + bar_w + pad, y0 + bar_h + round(30 * k)), (30, 30, 30), -1)
    out[y0:y0 + bar_h, x0:x0 + bar_w] = colours
    lo, hi = HEAT_RANGE
    at = x0 + round((1.0 - lo) / (hi - lo) * bar_w)
    cv2.line(out, (at, y0 - round(4 * k)), (at, y0 + bar_h + round(4 * k)), (255, 255, 255), max(1, round(2 * k)))
    small = 0.5 * k
    cv2.putText(out, "surface score / threshold", (x0, y0 - round(8 * k)), cv2.FONT_HERSHEY_SIMPLEX, small, (235, 235, 235), 1)
    for value, x in ((lo, x0), (1.0, at), (hi, x0 + bar_w)):
        label = f"{value:.1f}"
        (tw, _), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, small, 1)
        left = min(max(x - tw // 2, x0 - pad), x0 + bar_w + pad - tw)  # keep inside the key box
        cv2.putText(out, label, (left, y0 + bar_h + round(20 * k)), cv2.FONT_HERSHEY_SIMPLEX, small, (235, 235, 235), 1)


def render_damage(out, predictions):
    """Heat map inside each scored contact face (inferno colours on a fixed scale
    relative to the threshold), contact outline, strongest point and verdict."""
    out = out.copy()
    k = _text_scale(out)
    thick = max(2, round(2 * k / 0.55))
    drawn = False
    lo, hi = HEAT_RANGE
    for p in predictions:
        d = p.get("damage")
        if not d:
            continue
        heat = d["heatmap"]
        contact = np.asarray(p.get("contact", heat > 0), bool)
        scale = d["threshold"] or float(heat.max()) or 1.0
        scored = contact & (heat > 0)
        if scored.any():
            level = 0.12 + 0.88 * np.clip((heat[scored] / scale - lo) / (hi - lo), 0, 1)  # floor: scored-normal reads purple, not masked
            colours = cv2.applyColorMap((level * 255).astype(np.uint8)[:, None], cv2.COLORMAP_INFERNO)[:, 0, :]
            out[scored] = (0.35 * out[scored] + 0.65 * colours).astype("uint8")
        unscored = contact & ~scored  # edge band PatchCore does not score
        out[unscored] = (0.55 * out[unscored]).astype("uint8")
        contours, _ = cv2.findContours(contact.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
        cv2.drawContours(out, contours, -1, (255, 200, 0), max(1, thick // 2))
        flagged = bool(d.get("flagged"))
        if scored.any():
            py, px = np.unravel_index(int(np.argmax(np.where(scored, heat, 0))), heat.shape)
            cv2.drawMarker(out, (int(px), int(py)), (40, 40, 240) if flagged else (60, 200, 60),
                           cv2.MARKER_CROSS, round(34 * k), max(2, thick))
        x1, y1, x2, y2 = np.round(p["box"]).astype(int)
        if d["normalised_score"] is None:
            text, colour = f"surface {d['score']:.2f} (no threshold)", (200, 200, 200)
        elif flagged:
            text, colour = f"CHECK surface {d['normalised_score']:.2f}", (40, 40, 240)
        else:
            text, colour = f"surface OK {d['normalised_score']:.2f}", (60, 200, 60)
        y = min(out.shape[0] - 6, y2 + round(30 * k))
        cv2.putText(out, text, (max(0, x1), y), cv2.FONT_HERSHEY_SIMPLEX, k, (0, 0, 0), thick + 2)
        cv2.putText(out, text, (max(0, x1), y), cv2.FONT_HERSHEY_SIMPLEX, k, colour, thick)
        drawn = True
    if drawn:
        _heat_legend(out, k)
    return out


def damage_record(result):
    if result is None:
        return {"status": "not_scored", "reason": "no contact surface large enough to score"}
    peak = np.unravel_index(int(np.argmax(result["heatmap"])), result["heatmap"].shape)
    above = result["heatmap"] >= result["threshold"] if result["threshold"] else None
    return {
        "status": "flagged" if result["flagged"] else "within_normal" if result["threshold"] else "no_threshold",
        "score": result["score"],
        "threshold": result["threshold"],
        "normalised_score": result["normalised_score"],
        "scored_patch_cells": result["scored_cells"],
        "peak_xy_px": [int(peak[1]), int(peak[0])],
        "region_above_threshold": mask_geometry(above) if above is not None and above.any() else None,
        "review_required": True,
    }


def encode_jpeg(bgr, quality=88):
    ok, data = cv2.imencode(".jpg", bgr, [cv2.IMWRITE_JPEG_QUALITY, quality])
    if not ok:
        raise RuntimeError("Cannot encode JPEG")
    return data.tobytes()


# ---------------------------------------------------------------------------
# Pipeline
# ---------------------------------------------------------------------------
class InspectionPipeline:
    def __init__(self, choice: ModelChoice, device="auto", threshold=0.5, imgsz=768):
        from .inference import PadInspector

        self.choice = choice
        self.threshold = threshold
        self.inspector = PadInspector(choice.segmenter, choice.detector, device,
                                      threshold=threshold, conf=choice.conf, imgsz=imgsz)
        self.device = self.inspector.device
        self.damage = None
        if choice.damage is not None:
            from .anomaly import SurfaceDamageModel

            self.damage = SurfaceDamageModel.load(choice.damage, self.device)
            # Optional operating point chosen for this model folder; the model's own
            # stored (provisional) threshold is kept in the record for comparison.
            operating = _manifest(choice.folder).get("damage_operating_threshold")
            if operating:
                self.damage.info["stored_threshold"] = self.damage.threshold
                self.damage.threshold = float(operating["value"])
                self.damage.info["threshold_source"] = f"operating point: {operating['rule']}"
        self._hashes = {}

    @classmethod
    def from_args(cls, model_dir=None, detector=None, segmenter=None, damage=None,
                  conf=None, use_damage=True, device="auto", threshold=0.5, imgsz=768):
        return cls(resolve_models(model_dir, detector, segmenter, damage, conf, use_damage),
                   device, threshold, imgsz)

    @property
    def conf(self):
        return self.inspector.conf

    @conf.setter
    def conf(self, value):
        self.inspector.conf = float(value)

    def describe(self):
        c = self.choice
        lines = [f"Models: {c.folder}" + (f" (run {c.run_id})" if c.run_id else ""),
                 f"  stage 1 detector : {c.detector.name}   confidence {self.conf:.2f}, input {getattr(self.inspector,'imgsz',768)}",
                 f"  stage 2 U-Net    : {c.segmenter.name}"]
        if self.damage is not None:
            lines.append(f"  stage 3 damage   : {c.damage} (threshold {self.damage.threshold:.3f}, "
                         f"{self.damage.info.get('threshold_source', '')[:40]}...)")
        else:
            lines.append("  stage 3 damage   : off")
        return "\n".join(lines + [f"  note: {n}" for n in c.notes])

    def predict(self, image, damage=True):
        """Run the stages on a PIL RGB image; returns the raw prediction list."""
        predictions = self.inspector.predict(image)
        if damage and self.damage is not None:
            for p in predictions:
                p["damage"] = self.damage.score_surface(image, p["contact"])
        return predictions

    def draw(self, image_bgr, predictions, show_masks=True, damage=True):
        shown = render_overlay(image_bgr, predictions, show_masks)
        if damage and self.damage is not None:
            shown = render_damage(shown, predictions)
        return shown

    def _sha(self, path):
        if path not in self._hashes:
            self._hashes[path] = file_sha256(path)
        return self._hashes[path]

    def record(self, image, predictions, source=None, elapsed=None):
        source = {"inspection_id": uuid.uuid4().hex, **(source or {})}
        c = self.choice
        model_info = {
            "model_folder": c.folder.name, "run_id": c.run_id,
            "detector_file": c.detector.name, "detector_sha256": self._sha(c.detector),
            "segmenter_file": c.segmenter.name, "segmenter_sha256": self._sha(c.segmenter),
            "device": str(self.device),
        }
        record = make_record(predictions, image.size, source, model_info, self.conf, self.threshold)
        record['settings']['detector_image_size'] = getattr(self.inspector, 'imgsz', 768)
        statuses = []
        if self.damage is not None:
            record["model"].update({
                "damage_model_file": c.damage.name,
                "damage_model_sha256": self._sha(c.damage),
                "damage_threshold": self.damage.threshold,
                "damage_threshold_source": self.damage.info.get("threshold_source"),
            })
            for obj, prediction in zip(record["objects"], predictions):
                obj["surface_damage"] = damage_record(prediction.get("damage"))
                statuses.append(obj["surface_damage"]["status"])
            record["limitations"].append(DAMAGE_LIMITATION)
        record["summary"] = {
            "pads": len(predictions),
            "stages": ["detection", "contact_segmentation"] + (["surface_damage"] if self.damage else []),
            "surfaces_flagged": statuses.count("flagged"),
            "surfaces_within_normal": statuses.count("within_normal"),
            "surfaces_not_scored": statuses.count("not_scored"),
            "verdict": ("no_pads" if not predictions else
                        "check_surface" if "flagged" in statuses else
                        "surfaces_ok" if statuses and all(s == "within_normal" for s in statuses) else
                        "detected_only" if self.damage is None else "incomplete"),
        }
        if elapsed is not None:
            record["inference_seconds"] = elapsed
        return record

    def inspect(self, image, source=None, damage=True):
        """Full run: returns (JSON-ready record, overlay BGR image)."""
        started = time.perf_counter()
        predictions = self.predict(image, damage)
        elapsed = time.perf_counter() - started
        bgr = cv2.cvtColor(np.asarray(image), cv2.COLOR_RGB2BGR)
        overlay = self.draw(bgr, predictions, damage=damage)
        return self.record(image, predictions, source, elapsed), overlay


def overlay_base64(overlay_bgr, max_side=1600):
    h, w = overlay_bgr.shape[:2]
    scale = min(1.0, max_side / max(h, w))
    if scale < 1:
        overlay_bgr = cv2.resize(overlay_bgr, (round(w * scale), round(h * scale)), interpolation=cv2.INTER_AREA)
    return base64.b64encode(encode_jpeg(overlay_bgr)).decode()
