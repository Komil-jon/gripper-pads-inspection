"""Image-coordinate inspection records; no scanner or machine actuation."""

from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import tempfile

import cv2
import numpy as np


def file_sha256(path):
    digest = hashlib.sha256()
    with open(path, "rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def mask_geometry(mask):
    """Exact COCO-style uncompressed, column-major RLE plus contour tree."""
    mask = np.asarray(mask, dtype=bool)
    height, width = mask.shape
    flat = mask.ravel(order="F").astype(np.uint8)
    edges = np.flatnonzero(np.diff(np.r_[0, flat, 0]))
    counts = np.diff(np.r_[0, edges, flat.size]).astype(int).tolist()
    # When the last run is foreground, the trailing zero-length background run
    # is valid but unnecessary. Preserve the initial background run, even zero.
    if len(counts) > 1 and counts[-1] == 0:
        counts.pop()
    ys, xs = np.nonzero(mask)
    contours, hierarchy = cv2.findContours(
        mask.astype(np.uint8), cv2.RETR_TREE, cv2.CHAIN_APPROX_SIMPLE
    )
    rings = []
    if hierarchy is not None:
        for index, contour in enumerate(contours):
            rings.append(
                {
                    "index": index,
                    "parent_index": int(hierarchy[0, index, 3]),
                    "points_xy_px": contour[:, 0, :].astype(int).tolist(),
                }
            )
    return {
        "area_px": int(mask.sum()),
        "bbox_xyxy_px": (
            [int(xs.min()), int(ys.min()), int(xs.max() + 1), int(ys.max() + 1)]
            if xs.size
            else None
        ),
        "centroid_xy_px": [float(xs.mean()), float(ys.mean())] if xs.size else None,
        "contours": rings,
        "mask_rle": {"size": [height, width], "order": "F", "counts": counts},
    }


def make_record(predictions, size, source, model_info, conf, threshold):
    width, height = size
    objects = []
    for index, prediction in enumerate(predictions, 1):
        body = np.asarray(prediction["component"], bool)
        contact = np.asarray(prediction["contact"], bool)
        if body.shape != (height, width) or contact.shape != body.shape:
            raise ValueError("Prediction masks must match the exported source image")
        if np.any(contact & ~body):
            raise ValueError("Contact mask must be contained in the body")
        objects.append(
            {
                "instance_id": index,
                "class_name": "target_fingertip",
                "detection_score": float(prediction["score"]),
                "detection_bbox_xyxy_px": [float(x) for x in prediction["box"]],
                "body": mask_geometry(body),
                "contact_surface": mask_geometry(contact),
                "contact_status": (
                    "predicted_visible" if contact.any() else "not_predicted"
                ),
                "review_required": True,
            }
        )
    return {
        "schema_version": "1.0",
        "inspection_id": source["inspection_id"],
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "image": {**source, "width_px": width, "height_px": height},
        "coordinate_system": {
            "units": "pixels",
            "origin": "top_left",
            "x_direction": "right",
            "y_direction": "down",
            "image_orientation": "upright_saved_source",
            "bbox_convention": "xyxy; upper bounds exclusive for mask boxes",
            "contours": "pixel-centre coordinates; parent_index=-1 means outer ring; nested rings alternate holes/islands",
            "centroids": "mean foreground pixel centres; may lie outside a concave region",
        },
        "model": model_info,
        "settings": {"detector_confidence": conf, "segmentation_threshold": threshold},
        "objects": objects,
        "object_count": len(objects),
        "machine_mapping": {
            "calibrated": False,
            "scanner_coordinates": None,
            "laser_command_ready": False,
        },
        "limitations": [
            "Predictions need review; scores are not calibrated probabilities.",
            "No depth, physical units, defect severity or scanner commands are produced.",
            "Empty contact masks do not prove there is no physical contact surface.",
            "Camera-to-machine calibration and a fixed known inspection plane or 3D registration are required before scanner localisation.",
        ],
    }


def atomic_json(path, record):
    """Readers see either the previous complete record or the next complete record."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(
        dir=path.parent, prefix="." + path.name, suffix=".tmp"
    )
    try:
        with os.fdopen(fd, "w") as stream:
            json.dump(record, stream, indent=2, allow_nan=False)
            stream.write("\n")
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)
