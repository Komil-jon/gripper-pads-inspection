"""Simulated acquisition artifact and the contract for a future vendor SDK adapter.

No scanCONTROL register values, DLL ABI, or live scan commands are guessed here.
"""

import csv
import json
import math
from pathlib import Path

import numpy as np


def trajectory(move, times):
    """Ideal symmetric motion; not inferred encoder feedback."""
    distance, acceleration = move["distance_mm"], move["acceleration_mm_s2"]
    speed = move["peak_speed_mm_s"]
    ramp_time = speed / acceleration
    duration = move["ideal_duration_s"]
    times = np.asarray(times)
    return np.where(times < ramp_time, .5 * acceleration * times**2,
                    np.where(times <= duration - ramp_time,
                             .5 * acceleration * ramp_time**2 + speed * (times - ramp_time),
                             distance - .5 * acceleration * (duration - times)**2))


def simulate_scan(plan, output):
    """Write clearly synthetic X/Z profiles with ideal belt positions and audit log."""
    output = Path(output)
    output.mkdir(parents=True, exist_ok=False)
    if plan.get("scan_move") is None:
        raise ValueError(plan.get("scan_error") or "Scan cannot be planned for this pad")
    move = plan["scan_move"]
    count = math.floor(move["ideal_duration_s"] * plan["profile_rate_hz"]) + 1
    if count > 200000:
        raise ValueError("Simulation exceeds 200,000 profiles")
    times = np.arange(count) / plan["profile_rate_hz"]
    distances = trajectory(move, times)
    low, high = plan["scan_window_distance_mm"]
    station = plan["station"]
    cross = np.linspace(*station["scan"]["usable_t_range_mm"], 33)
    g = plan["geometry"]
    leading_before_scan = g["s_max_mm"] + plan["position_move"]["distance_mm"]
    line = station["scan"]["laser_line_s_mm"]
    pad_entry = line - leading_before_scan
    pad_exit = pad_entry + g["length_along_belt_mm"]
    included = 0
    with (output / "profiles.jsonl").open("w") as raw, (output / "points.csv").open("w", newline="") as cloud:
        writer = csv.writer(cloud)
        writer.writerow(["sequence", "time_s", "belt_travel_mm_simulated", "t_mm", "z_mm_simulated", "inside_scan_window"])
        for sequence, (time_s, distance) in enumerate(zip(times, distances)):
            inside = bool(low <= distance <= high)
            included += inside
            on_pad = (cross >= g["t_min_mm"]) & (cross <= g["t_max_mm"]) & (pad_entry <= distance <= pad_exit)
            z = np.where(on_pad, 3.0, 0.0)  # illustrative slab, not predicted pad geometry
            profile = {"simulated": True, "sequence": sequence, "time_s": float(time_s),
                       "time_source": "ideal_simulation", "belt_travel_mm": float(distance),
                       "position_source": "ideal_motion_simulation", "inside_scan_window": inside,
                       "t_mm": cross.tolist(), "z_mm": z.tolist(), "valid": [True] * len(cross)}
            raw.write(json.dumps(profile, allow_nan=False) + "\n")
            writer.writerows((sequence, float(time_s), float(distance), float(t), float(h), inside) for t, h in zip(cross, z))
    events = [
        {"state": "stationary_detection", "inspection_id": plan["inspection_id"]},
        {"state": "positioning", "move": plan["position_move"]},
        {"state": "scanner_ready", "backend": "simulation"},
        {"state": "scanning", "move": move},
        {"state": "stopped"}, {"state": "saved", "profiles": count}]
    manifest = {"simulated": True, "hardware_commands_sent": False,
                "scanner": "SIMULATED — not scanCONTROL measurements", "plan": plan,
                "profile_count": count, "profiles_in_scan_window": included,
                "events": events, "files": ["profiles.jsonl", "points.csv"],
                "limitations": ["Synthetic slab surface; ideal acceleration, no vibration, latency, slip or missing profiles.",
                                "For hardware: preserve vendor raw bytes, device timestamps, sequence counters, validity flags and encoder positions when available."]}
    (output / "manifest.json").write_text(json.dumps(manifest, indent=2, allow_nan=False) + "\n")
    return manifest
