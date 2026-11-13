"""Planar image-to-belt calibration. Coordinates: s along travel, t across belt."""

import numpy as np


def points(value, name):
    value = np.asarray(value, dtype=float)
    if value.ndim != 2 or value.shape[1] != 2 or not np.isfinite(value).all():
        raise ValueError(f"{name} must be finite Nx2 coordinates")
    return value


def project(xy, homography):
    xy = points(xy, "image points")
    h = np.asarray(homography, dtype=float)
    if h.shape != (3, 3) or not np.isfinite(h).all() or np.linalg.matrix_rank(h) != 3:
        raise ValueError("Homography must be finite and invertible")
    mapped = np.c_[xy, np.ones(len(xy))] @ h.T
    w = mapped[:, 2]
    if np.any(np.abs(w) < 1e-9) or (len(w) and w.min() < 0 < w.max()):
        raise ValueError("Calibration crosses the projective horizon")
    return mapped[:, :2] / w[:, None]


def _normalise(xy):
    centre = xy.mean(axis=0)
    distance = np.linalg.norm(xy - centre, axis=1).mean()
    if distance < 1e-9:
        raise ValueError("Calibration points are coincident")
    scale = np.sqrt(2) / distance
    h = np.array([[scale, 0, -scale * centre[0]],
                  [0, scale, -scale * centre[1]], [0, 0, 1]])
    return project(xy, h), h


def fit_homography(image_xy, belt_st):
    """Normalised DLT; no external calibration library or implicit units."""
    image_xy, belt_st = points(image_xy, "image"), points(belt_st, "belt")
    if image_xy.shape != belt_st.shape or len(image_xy) < 4:
        raise ValueError("Need at least four paired, non-collinear calibration points")
    a, ha = _normalise(image_xy)
    b, hb = _normalise(belt_st)
    rows = []
    for (x, y), (s, t) in zip(a, b):
        rows.extend([[-x, -y, -1, 0, 0, 0, s*x, s*y, s],
                     [0, 0, 0, -x, -y, -1, t*x, t*y, t]])
    rows = np.asarray(rows)
    if np.linalg.matrix_rank(rows) < 8:
        raise ValueError("Calibration points do not constrain a homography")
    _, _, vh = np.linalg.svd(rows, full_matrices=True)
    h = np.linalg.inv(hb) @ vh[-1].reshape(3, 3) @ ha
    h /= np.linalg.norm(h)
    project(image_xy, h)
    return h


def calibrate(data, max_error_mm):
    if not np.isfinite(max_error_mm) or max_error_mm <= 0:
        raise ValueError("max_error_mm must be positive")
    fit = data["fit"]
    check = data["check"]
    image = points(fit["image_xy_px"], "fit image")
    checks = points(check["image_xy_px"], "check image")
    expected = points(check["belt_st_mm"], "check belt")
    if len(checks) < 4 or checks.shape != expected.shape:
        raise ValueError("Need at least four independent check points")
    if any(np.linalg.norm(image - p, axis=1).min() < 1e-6 for p in checks):
        raise ValueError("Check points must differ from fit points")
    h = fit_homography(image, fit["belt_st_mm"])
    errors = np.linalg.norm(project(checks, h) - expected, axis=1)
    if errors.max() > max_error_mm:
        raise ValueError(f"Independent mapping error {errors.max():.3f} mm exceeds limit")
    return {"homography_px_to_st_mm": h.tolist(), "calibrated": True,
            "check_max_error_mm": float(errors.max()),
            "check_rms_error_mm": float(np.sqrt(np.mean(errors**2))),
            "calibration_id": data["calibration_id"],
            "image_size_px": data["image_size_px"],
            "valid_roi_xyxy_px": data["valid_roi_xyxy_px"],
            "plane_description": data["plane_description"]}
