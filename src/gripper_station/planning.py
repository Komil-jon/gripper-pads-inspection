"""Pure planning: never opens a serial port or enables a laser."""

from copy import deepcopy
import math

import numpy as np

from .calibration import project


def positive(value, name):
    value = float(value)
    if not math.isfinite(value) or value <= 0:
        raise ValueError(f"{name} must be finite and positive")
    return value


def move_spec(distance_mm, speed_mm_s, acceleration_mm_s2, pulses_per_mm):
    """Finite, symmetric trapezoidal/triangular move starting and ending at rest."""
    distance = positive(distance_mm, "distance_mm")
    speed = positive(speed_mm_s, "speed_mm_s")
    accel = positive(acceleration_mm_s2, "acceleration_mm_s2")
    ppm = positive(pulses_per_mm, "pulses_per_mm")
    pulses = math.floor(distance * ppm + 0.5)
    rate = math.floor(speed * ppm + 0.5)
    ramp = math.floor(accel * ppm + 0.5)
    if not 1 <= pulses <= 1000000 or not 1 <= rate <= 2000 or not 1 <= ramp <= 20000:
        raise ValueError("Move exceeds firmware pulse/rate/acceleration limits or rounds to zero")
    actual_distance, actual_speed, actual_accel = pulses / ppm, rate / ppm, ramp / ppm
    peak = min(actual_speed, math.sqrt(actual_distance * actual_accel))
    duration = actual_distance / peak + peak / actual_accel
    return {"requested_distance_mm": distance, "distance_mm": actual_distance,
            "speed_mm_s": actual_speed, "acceleration_mm_s2": actual_accel,
            "pulses": pulses, "rate_pulses_s": rate, "acceleration_pulses_s2": ramp,
            "ideal_duration_s": duration, "peak_speed_mm_s": peak}


def body_geometry(obj, image_size, calibration):
    body = obj["body"]
    # The body, rather than the contact patch or detector box, determines travel.
    rings = [r["points_xy_px"] for r in body["contours"] if r["parent_index"] == -1]
    if not rings or body["area_px"] <= 0:
        raise ValueError("No pad-body silhouette; cannot determine object length")
    xy = np.concatenate([np.asarray(r, float).reshape(-1, 2) for r in rings])
    width, height = image_size
    if not np.isfinite(xy).all() or (xy < 1).any() or (xy[:, 0] >= width - 1).any() or (xy[:, 1] >= height - 1).any():
        raise ValueError("Pad touches image border or has invalid contours; full length is unknown")
    # Enclose foreground pixel cells, not merely their centres. Perspective and
    # a rotated camera may put physical extrema away from image left/right.
    corners = (xy[:, None, :] + np.array([[-.5, -.5], [-.5, .5], [.5, -.5], [.5, .5]])).reshape(-1, 2)
    roi = np.asarray(calibration["valid_roi_xyxy_px"], float)
    if roi.shape != (4,) or not np.isfinite(roi).all() or np.any(roi[2:] <= roi[:2]):
        raise ValueError("Invalid calibrated ROI")
    if (corners < roi[:2]).any() or (corners > roi[2:]).any():
        raise ValueError("Pad is outside the validated camera ROI")
    st = project(corners, calibration["homography_px_to_st_mm"])
    left = xy[np.lexsort((xy[:, 1], xy[:, 0]))[0]]
    return {"leftmost_xy_px": left.tolist(), "leftmost_st_mm": project([left], calibration["homography_px_to_st_mm"])[0].tolist(),
            "s_min_mm": float(st[:, 0].min()), "s_max_mm": float(st[:, 0].max()),
            "t_min_mm": float(st[:, 1].min()), "t_max_mm": float(st[:, 1].max())}


def plan_scan(record, station):
    """Single stationary pad; +s is the verified direction of belt movement."""
    config = deepcopy(station)
    camera, belt, scan = config["camera"], config["conveyor"], config["scan"]
    image_size = [record["image"]["width_px"], record["image"]["height_px"]]
    if image_size != camera["image_size_px"]:
        raise ValueError("Image resolution differs from camera calibration")
    if len(record["objects"]) != 1:
        raise ValueError("First integration supports exactly one fully visible pad")
    obj = record["objects"][0]
    score = float(obj["detection_score"])
    confidence = float(scan["min_detection_score"])
    if not 0 <= confidence <= 1 or not math.isfinite(score) or score < confidence:
        raise ValueError("Pad detection is below the station confidence threshold")
    g = body_geometry(obj, image_size, camera)
    length = g["s_max_mm"] - g["s_min_mm"]
    transverse = np.asarray(scan["usable_t_range_mm"], float)
    if transverse.shape != (2,) or not np.isfinite(transverse).all() or transverse[0] >= transverse[1]:
        raise ValueError("Invalid scanner usable transverse range")
    if g["t_min_mm"] < transverse[0] or g["t_max_mm"] > transverse[1]:
        raise ValueError("Pad exceeds the usable laser line; conveyor cannot correct lateral position")
    speed = positive(scan["speed_mm_s"], "scan speed")
    acceleration = positive(belt["acceleration_mm_s2"], "belt acceleration")
    ppm = positive(belt["pulses_per_mm"], "pulses_per_mm")
    margin = positive(scan["edge_margin_mm"], "edge margin")
    rate = positive(scan["profile_rate_hz"], "profile rate")
    line = float(scan["laser_line_s_mm"])
    if not math.isfinite(line):
        raise ValueError("Laser line position must be finite")
    # Leave room to accelerate BEFORE the leading edge enters the measured
    # window, then decelerate AFTER the trailing edge leaves it.
    realised_speed = math.floor(speed * ppm + .5) / ppm
    realised_accel = math.floor(acceleration * ppm + .5) / ppm
    positive(realised_accel, "quantised acceleration")
    ramp_distance = realised_speed**2 / (2 * realised_accel) + 2 / ppm
    clearance = margin + ramp_distance
    position = line - g["s_max_mm"] - clearance
    if position <= 0:
        raise ValueError("Pad is too far downstream: no forward positioning move remains")
    positioning = move_spec(position, belt["position_speed_mm_s"], acceleration, ppm)
    rounding_error = positioning["distance_mm"] - position
    scan_move = move_spec(length + 2 * clearance, speed, acceleration, ppm)
    max_travel = positive(belt["max_cycle_travel_mm"], "maximum cycle travel")
    if positioning["distance_mm"] + scan_move["distance_mm"] > max_travel:
        raise ValueError("Cycle exceeds the configured forward travel limit")
    window_start = clearance - rounding_error - margin
    window_end = clearance - rounding_error + length + margin
    if window_start < realised_speed**2 / (2 * realised_accel) or scan_move["distance_mm"] - window_end < realised_speed**2 / (2 * realised_accel):
        raise ValueError("Quantised move has insufficient acceleration/deceleration clearance")
    return {"schema_version": "1.0", "inspection_id": record["inspection_id"],
            "instance_id": obj["instance_id"], "simulation_only": not (camera.get("calibrated") is True and belt.get("calibrated") is True),
            "hardware_ready": False, "scanner_backend": "not_configured",
            "station": config, "geometry": {**g, "length_along_belt_mm": length},
            "position_move": positioning, "scan_move": scan_move,
            "scan_window_distance_mm": [window_start, window_end],
            "profile_rate_hz": rate, "nominal_spacing_mm": scan_move["speed_mm_s"] / rate,
            "expected_profiles_in_window": math.ceil((length + 2 * margin) / scan_move["speed_mm_s"] * rate),
            "limitations": ["Single stationary pad on the calibrated plane; fixed camera and laser line.",
                            "Commanded pulses do not prove belt displacement; slip and missed steps require measurement.",
                            "Profile spacing is sampling pitch, not measurement accuracy.",
                            "Scanner SDK backend and physical repeatability validation are still required."]}
