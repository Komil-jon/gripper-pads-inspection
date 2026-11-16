"""Normalised profile import and descriptive surface analysis (not defect severity)."""

import csv
import io
import json
import math

import numpy as np

MAX_POINTS = 1_000_000


def number(value, name):
    result = float(value)
    if not math.isfinite(result):
        raise ValueError(f"{name} must be finite")
    return result


def normalise_profiles(rows):
    if not isinstance(rows, list) or not rows or len(rows) > 100000:
        raise ValueError("Supply 1–100,000 profiles")
    result, count, previous = [], 0, -1
    for row in rows:
        sequence = row.get("sequence", len(result))
        if type(sequence) is not int or sequence <= previous:
            raise ValueError("Profile sequence numbers must be increasing integers")
        previous = sequence
        x, z = row.get("t_mm"), row.get("z_mm")
        if not isinstance(x, list) or not isinstance(z, list) or len(x) != len(z) or not len(x):
            raise ValueError("Each profile needs matching t_mm and z_mm arrays")
        count += len(x)
        if count > MAX_POINTS:
            raise ValueError("Profile import exceeds one million samples")
        valid = row.get("valid", [v is not None for v in z])
        if len(valid) != len(x) or any(type(v) is not bool for v in valid):
            raise ValueError("valid must be a boolean array matching the samples")
        x = [number(v, "t_mm") for v in x]
        z = [number(v, "z_mm") if good else None for v, good in zip(z, valid)]
        profile = {"sequence": sequence, "t_mm": x, "z_mm": z, "valid": valid,
                   "inside_scan_window": row.get("inside_scan_window", True) is True}
        for key in ("time_s", "belt_travel_mm"):
            profile[key] = number(row[key], key) if row.get(key) is not None else None
        profile["position_source"] = str(row.get("position_source", "imported_unverified"))[:100]
        profile["simulated"] = row.get("simulated") is True
        result.append(profile)
    flags = {p["simulated"] for p in result}
    if len(flags) != 1:
        raise ValueError("Do not mix simulated and other profiles in one run")
    return result


def import_profiles(raw, filename):
    text = raw.decode("utf-8-sig")
    if filename.lower().endswith(".csv"):
        grouped = {}
        for row in csv.DictReader(io.StringIO(text)):
            sequence = int(row["sequence"])
            simulated = "z_mm_simulated" in row or row.get("simulated", "false").lower() in ("true", "1")
            entry = grouped.setdefault(sequence, {"sequence": sequence, "t_mm": [], "z_mm": [], "valid": [],
                                                   "time_s": row.get("time_s") or None,
                                                   "belt_travel_mm": row.get("belt_travel_mm") or row.get("belt_travel_mm_simulated") or None,
                                                   "simulated": simulated,
                                                   "inside_scan_window": row.get("inside_scan_window", "true").lower() in ("true", "1")})
            current_s = row.get("belt_travel_mm") or row.get("belt_travel_mm_simulated") or None
            if entry["belt_travel_mm"] != current_s or entry["simulated"] != simulated:
                raise ValueError("Rows in one profile must share belt travel and provenance")
            z = row.get("z_mm", row.get("z_mm_simulated"))
            flag = row.get("valid", "true").lower()
            if flag not in ("1", "true", "0", "false"):
                raise ValueError("CSV valid values must be true/false or 1/0")
            good = flag in ("1", "true") and z not in (None, "")
            entry["t_mm"].append(row["t_mm"])
            entry["z_mm"].append(z)
            entry["valid"].append(good)
        rows = list(grouped.values())
    else:
        try:
            payload = json.loads(text)
            rows = (payload.get("profiles") if "profiles" in payload else [payload]) if isinstance(payload, dict) else payload
        except json.JSONDecodeError:
            rows = [json.loads(line) for line in text.splitlines() if line.strip()]
    return normalise_profiles(rows)


def analyse(profiles, roi=None):
    selected = [p for p in profiles if p["inside_scan_window"]]
    if not selected:
        raise ValueError("No profiles inside the scan window")
    points, valid_count, total = [], 0, 0
    has_positions = all(p["belt_travel_mm"] is not None for p in selected)
    for index, p in enumerate(selected):
        total += len(p["valid"])
        s = p["belt_travel_mm"] if has_positions else index
        for t, z, good in zip(p["t_mm"], p["z_mm"], p["valid"]):
            if good:
                points.append([t, s, z])
                valid_count += 1
    if valid_count < 3:
        raise ValueError("At least three valid samples are required for analysis")
    cloud = np.asarray(points)
    geometry = cloud
    if roi is not None:
        geometry = cloud[(cloud[:, 0] >= roi[0]) & (cloud[:, 0] <= roi[1]) &
                         (cloud[:, 1] >= roi[2]) & (cloud[:, 1] <= roi[3])]
        if len(geometry) < 3:
            raise ValueError("Fewer than three samples inside the pad envelope")
    z = geometry[:, 2]
    plane_rms = None
    if has_positions:
        a = np.c_[geometry[:, :2], np.ones(len(geometry))]
        if np.linalg.matrix_rank(a) == 3:
            coefficients = np.linalg.lstsq(a, z, rcond=None)[0]
            plane_rms = float(np.sqrt(np.mean((z - a @ coefficients)**2)))
    dropped = sum(max(0, b["sequence"] - a["sequence"] - 1) for a, b in zip(profiles, profiles[1:]))
    valid_percent = valid_count / total * 100
    simulated = profiles[0]["simulated"]
    verdict = "preview_complete" if simulated else "check_data" if dropped or valid_percent < 95 else "ready_for_review"
    summary = {"profile_count": len(profiles), "profiles_in_window": len(selected), "valid_points": valid_count,
               "valid_percent": valid_percent, "missing_sequences": dropped,
               "median_height_mm": float(np.median(z)), "min_height_mm": float(z.min()), "max_height_mm": float(z.max()),
               "height_span_p95_p5_mm": float(np.percentile(z, 95) - np.percentile(z, 5)),
               "plane_rms_mm": plane_rms, "longitudinal_units": "mm" if has_positions else "profile_index",
               "simulated": simulated, "verdict": verdict,
               "provenance": "simulation" if simulated else "imported_unverified",
               "geometry_region": "camera_pad_envelope" if roi else "full_scan_window",
               "geometry_points": len(geometry),
               "interpretation": "Descriptive geometry and data quality; no validated crack severity or holding-strength prediction."}
    # Bound the browser payload without discarding the original stored stream.
    column_stride = max(1, math.ceil(max(len(p["t_mm"]) for p in selected) / 128))
    row_stride = max(1, math.ceil(sum(math.ceil(len(p["t_mm"]) / column_stride) for p in selected) / 8000))
    view = []
    for index in range(0, len(selected), row_stride):
        p = selected[index]
        s = p["belt_travel_mm"] if has_positions else index
        for i in range(0, len(p["t_mm"]), column_stride):
            if p["valid"][i]:
                view.append([p["t_mm"][i], s, p["z_mm"][i]])
    profile_stride = max(1, math.ceil(len(profiles) / 200))
    return {"summary": summary, "points": view[:8000],
            "profiles": profiles[::profile_stride], "bounds": [cloud.min(axis=0).tolist(), cloud.max(axis=0).tolist()]}
