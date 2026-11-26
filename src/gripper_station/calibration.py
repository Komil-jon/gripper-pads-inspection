"""Planar image-to-belt calibration. Coordinates: s along travel, t across belt."""

import numpy as np
import hashlib
import json


MAX_LINE_TILT_DEG = 15


def same_phone_stream(input_source, camera_id):
    """True when the live phone stream has the calibrated geometry.

    The app's camera id is "<device id>:<width>:<height>:<mode>". Android's WebView can
    issue a new device id after an app update or restart although the phone (and so the
    mapping) is unchanged; the mapping depends on the stream geometry and on the phone
    not moving, which no id can show (the ruler checks do). So compare the geometry.
    """
    source = str(input_source or '')
    if not source.startswith('phone:') or not camera_id:
        return False
    return source[len('phone:'):].split(':')[1:] == str(camera_id).split(':')[1:]


def line_offset(stop, t):
    """Along-belt offset of the (possibly tilted) stop line at transverse position t,
    relative to its value s_mm at the middle of the two marks."""
    return float(stop.get("slope_s_per_t", 0.0)) * (np.asarray(t, float) - float(stop.get("t_mid_mm", 0.0)))


def rotate_mapping(homography, angle_rad):
    """Rotate belt coordinates by -angle so that a travel direction at `angle_rad`
    (measured from +s towards +t) becomes +s. Distances and check errors are unchanged."""
    c, s = np.cos(angle_rad), np.sin(angle_rad)
    rotation = np.array([[c, s, 0], [-s, c, 0], [0, 0, 1]])
    return rotation @ np.asarray(homography, float)


def camera_pose(camera, height_mm):
    """Camera centre above the belt plane from the image-to-belt homography.

    Pinhole camera with square pixels and the principal point at the image centre;
    the focal length is chosen so the recovered height equals the measured
    lens-to-belt height. Returns the foot point (s, t) under the lens, the height
    and the tilt of the optical axis from vertical.
    """
    height_mm = float(height_mm)
    if not np.isfinite(height_mm) or height_mm <= 0:
        raise ValueError("Camera height must be positive")
    w, h = camera["image_size_px"]
    g = np.linalg.inv(np.asarray(camera["homography_px_to_st_mm"], float))  # belt -> pixel
    cx, cy = (w - 1) / 2, (h - 1) / 2
    centre = project([[cx, cy], [cx + 1, cy], [cx, cy + 1]], camera["homography_px_to_st_mm"])
    mm_per_px = (np.linalg.norm(centre[1] - centre[0]) + np.linalg.norm(centre[2] - centre[0])) / 2

    def decompose(f):
        k_inv = np.array([[1 / f, 0, -cx / f], [0, 1 / f, -cy / f], [0, 0, 1]])
        m = k_inv @ g
        scale = 2 / (np.linalg.norm(m[:, 0]) + np.linalg.norm(m[:, 1]))
        if (scale * m[:, 2])[2] < 0:
            scale = -scale
        r1, r2, translation = scale * m[:, 0], scale * m[:, 1], scale * m[:, 2]
        u, _, vt = np.linalg.svd(np.c_[r1, r2, np.cross(r1, r2)])
        rotation = u @ vt
        centre_world = -rotation.T @ translation
        return centre_world, rotation

    f = height_mm / mm_per_px
    for _ in range(20):  # fixed point: focal length that reproduces the measured height
        centre_world, rotation = decompose(f)
        f *= height_mm / abs(centre_world[2])
    centre_world, rotation = decompose(f)
    axis = rotation.T @ np.array([0, 0, 1.0])
    tilt = float(np.degrees(np.arccos(min(1.0, abs(axis[2])))))
    return {"foot_st_mm": [float(centre_world[0]), float(centre_world[1])], "height_mm": float(abs(centre_world[2])),
            "focal_px": float(f), "axis_tilt_deg": tilt, "mm_per_px_centre": float(mm_per_px)}


def correct_parallax(st, pose, pad_height_mm):
    """Move points seen on the pad's top face (height h) back to their vertical position.

    A top-face point that projects to belt point p lies above q = F + (p - F)(H - h)/H,
    where F is the foot point under the lens and H the camera height. Only points
    farther along travel than the foot point are on the far (top-edge) side of the
    outline; points facing the camera are the bottom edge, already on the belt.
    """
    st = np.asarray(st, float)
    h = float(pad_height_mm or 0)
    if h <= 0 or not pose:
        return st
    foot, height = np.asarray(pose["foot_st_mm"], float), float(pose["height_mm"])
    if h >= height:
        raise ValueError("Pad height must be below the camera height")
    out = st.copy()
    far = st[:, 0] > foot[0]
    out[far] = foot + (st[far] - foot) * (height - h) / height
    return out


def mapping_fingerprint(camera):
    values = {k: camera[k] for k in ("homography_px_to_st_mm", "image_size_px", "calibration_id")}
    return hashlib.sha256(json.dumps(values, sort_keys=True).encode()).hexdigest()


def stop_line_from_marks(image_xy, camera, clearance_mm=2, tolerance_mm=.5):
    """Two marks locate a transverse line using an EXISTING planar calibration."""
    xy = points(image_xy, "stop-line marks")
    if xy.shape != (2, 2):
        raise ValueError("Select exactly two stop-line marks, one on each side of the belt")
    size = np.asarray(camera["image_size_px"])
    if (xy < 0).any() or (xy >= size).any():
        raise ValueError("Stop-line marks must be inside the calibrated image")
    st = project(xy, camera["homography_px_to_st_mm"])
    clearance, tolerance = float(clearance_mm), float(tolerance_mm)
    if not np.isfinite([clearance, tolerance]).all() or clearance <= 0 or tolerance <= 0:
        raise ValueError("Stop clearance and positioning tolerance must be positive")
    error = float(camera.get("check_max_error_mm", 0))
    if not np.isfinite(error) or error < 0:
        raise ValueError("Invalid camera check error")
    if abs(st[0, 1] - st[1, 1]) < 10:
        raise ValueError("Select marks across the two belt sides, at least 10 mm apart")
    # A hand-placed line is never perfectly square to travel. The planner measures
    # every pad point against the line itself (line_offset), so tilt costs no extra
    # clearance; only an implausible tilt (marks not across the belt) is refused.
    tilt = abs(float(st[0, 0] - st[1, 0]))
    span = abs(float(st[0, 1] - st[1, 1]))
    if tilt > np.tan(np.radians(MAX_LINE_TILT_DEG)) * span:
        raise ValueError(f"The stop-line marks are {np.degrees(np.arctan2(tilt, span)):.0f} deg from square to belt travel "
                         f"(limit {MAX_LINE_TILT_DEG} deg). Click one mark on each side of the belt, straight across it")
    needed = error + tolerance
    if clearance <= needed:
        raise ValueError(f"Stop clearance must exceed camera check error + positioning tolerance "
                         f"({error:.2f} + {tolerance:.2f} = {needed:.2f} mm); set at least {np.ceil(needed * 2) / 2 + 0.5:.1f} mm")
    slope = float((st[1, 0] - st[0, 0]) / (st[1, 1] - st[0, 1]))
    return {"points_xy_px": xy.tolist(), "s_mm": float(st[:, 0].mean()), "tilt_mm": tilt,
            "slope_s_per_t": slope, "t_mid_mm": float(st[:, 1].mean()),
            "tilt_deg": float(np.degrees(np.arctan(slope))),
            "t_range_mm": [float(st[:, 1].min()), float(st[:, 1].max())],
            "clearance_mm": clearance, "tolerance_mm": tolerance,
            "camera_mapping_sha256": mapping_fingerprint(camera),
            "calibrated": camera.get("calibrated") is True}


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
            **({"verified_region_xyxy_px": data["verified_region_xyxy_px"]} if "verified_region_xyxy_px" in data else {}),
            "plane_description": data["plane_description"]}
