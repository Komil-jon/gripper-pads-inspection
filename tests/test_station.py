import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from gripper_station.calibration import calibrate, fit_homography, project
from gripper_station.planning import move_spec, plan_scan
from gripper_station.acquisition import simulate_scan, trajectory
from gripper_station.conveyor import SerialConveyor


def fixtures():
    return (json.loads((ROOT / "examples/station/single_pad.json").read_text()),
            json.loads((ROOT / "configs/station/fixed.example.json").read_text()))


class CalibrationTests(unittest.TestCase):
    def test_perspective_fit_and_independent_validation(self):
        data = json.loads((ROOT / "examples/station/calibration_points.example.json").read_text())
        h = np.array([[.2, .03, -100], [.01, .3, -50], [.0001, .0002, 1]])
        for group in (data["fit"], data["check"]):
            group["belt_st_mm"] = project(group["image_xy_px"], h).tolist()
        result = calibrate(data, .001)
        self.assertTrue(result["calibrated"])
        self.assertLess(result["check_max_error_mm"], 1e-9)
        data["check"]["belt_st_mm"][0][0] += 2
        with self.assertRaisesRegex(ValueError, "exceeds limit"):
            calibrate(data, .5)

    def test_degenerate_points_horizon_and_reused_checks_fail(self):
        with self.assertRaises(ValueError):
            fit_homography([[0, 0], [1, 0], [2, 0], [3, 0]], [[0, 0], [2, 0], [4, 0], [6, 0]])
        with self.assertRaisesRegex(ValueError, "horizon"):
            project([[0, 0], [2, 0]], [[1, 0, 0], [0, 1, 0], [1, 0, -1]])
        data = json.loads((ROOT / "examples/station/calibration_points.example.json").read_text())
        data["check"] = copy.deepcopy(data["fit"])
        with self.assertRaisesRegex(ValueError, "differ"):
            calibrate(data, .5)


class ScanPlanTests(unittest.TestCase):
    def test_leading_edge_length_margins_and_sampling(self):
        record, station = fixtures()
        plan = plan_scan(record, station)
        self.assertAlmostEqual(plan["geometry"]["length_along_belt_mm"], 16)
        self.assertEqual(plan["geometry"]["leftmost_xy_px"], [500, 300])
        self.assertAlmostEqual(plan["nominal_spacing_mm"], .05)
        self.assertTrue(plan["simulation_only"])
        self.assertFalse(plan["hardware_ready"])
        # The rightmost edge is upstream of the laser after positioning.
        leading = plan["geometry"]["s_max_mm"] + plan["position_move"]["distance_mm"]
        self.assertLess(leading, station["scan"]["laser_line_s_mm"])
        move = plan["scan_move"]
        ramp = move["speed_mm_s"]**2 / (2 * move["acceleration_mm_s2"])
        low, high = plan["scan_window_distance_mm"]
        self.assertGreater(low, ramp)
        self.assertGreater(move["distance_mm"] - high, ramp)
        self.assertAlmostEqual(high - low, 20)

    def test_rotated_camera_uses_physical_extent_not_image_width(self):
        record, station = fixtures()
        station["camera"]["homography_px_to_st_mm"] = [[0, .2, -72], [-.2, 0, 128], [0, 0, 1]]
        plan = plan_scan(record, station)
        self.assertAlmostEqual(plan["geometry"]["length_along_belt_mm"], 24)

    def test_reject_ambiguous_or_unscannable_geometry(self):
        record, station = fixtures()
        mutations = [
            lambda r, s: r["objects"].append(copy.deepcopy(r["objects"][0])),
            lambda r, s: r["objects"].clear(),
            lambda r, s: r["image"].update(width_px=640),
            lambda r, s: r["objects"][0].update(detection_score=.1),
            lambda r, s: r["objects"][0]["body"].update(contours=[]),
            lambda r, s: r["objects"][0]["body"]["contours"][0]["points_xy_px"].append([0, 300]),
            lambda r, s: s["camera"].update(valid_roi_xyxy_px=[550, 100, 1180, 620]),
            lambda r, s: s["scan"].update(usable_t_range_mm=[0, 1]),
            lambda r, s: s["scan"].update(laser_line_s_mm=-100),
            lambda r, s: s["conveyor"].update(max_cycle_travel_mm=10),
            lambda r, s: s["scan"].update(profile_rate_hz=float("nan")),
        ]
        for mutation in mutations:
            r, s = copy.deepcopy(record), copy.deepcopy(station)
            s["scan"]["laser_line_measured"] = True  # scan geometry is enforced once the laser is measured
            mutation(r, s)
            with self.subTest(mutation=mutation), self.assertRaises(ValueError):
                plan_scan(r, s)

    def test_pulse_quantisation_and_short_triangular_move(self):
        spec = move_spec(.11, 5, 10, 40)
        self.assertEqual(spec["pulses"], 4)
        self.assertAlmostEqual(spec["distance_mm"], .1)
        self.assertAlmostEqual(spec["peak_speed_mm_s"], 1)
        np.testing.assert_allclose(trajectory(spec, [0, spec["ideal_duration_s"]]), [0, .1])
        for distance in (0, -.1, float("inf"), .0001):
            with self.assertRaises(ValueError):
                move_spec(distance, 5, 10, 40)

    def test_simulation_preserves_profile_sequence_and_explicit_provenance(self):
        record, station = fixtures()
        plan = plan_scan(record, station)
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "run"
            manifest = simulate_scan(plan, output)
            profiles = [json.loads(x) for x in (output / "profiles.jsonl").read_text().splitlines()]
            self.assertFalse(manifest["hardware_commands_sent"])
            self.assertTrue(all(p["simulated"] for p in profiles))
            self.assertEqual([p["sequence"] for p in profiles], list(range(len(profiles))))
            self.assertEqual(manifest["profiles_in_scan_window"], sum(p["inside_scan_window"] for p in profiles))
            self.assertGreater(manifest["profiles_in_scan_window"], 0)
            positions = [p["belt_travel_mm"] for p in profiles]
            self.assertTrue(np.all(np.diff(positions) > 0))
            selected = np.array([p["belt_travel_mm"] for p in profiles if p["inside_scan_window"]])
            np.testing.assert_allclose(np.diff(selected), .05, atol=1e-9)
            with self.assertRaises(FileExistsError):
                simulate_scan(plan, output)


class FakeSerial:
    def __init__(self, *args, result="success", **kwargs):
        self.queue, self.sent, self.result, self.closed = [], [], result, False

    def write(self, value):
        line = value.decode().strip()
        self.sent.append(line)
        if line == "HELLO":
            self.queue.append("STATION 1 IDLE")
        if line.startswith("MOVE "):
            _, identifier, count, _, _ = line.split()
            replies = {"success": [f"ACK {identifier}", f"DONE {identifier} {count}"],
                       "wrong_count": [f"ACK {identifier}", f"DONE {identifier} 1"],
                       "unacknowledged": [f"DONE {identifier} {count}"],
                       "reset": [f"ACK {identifier}", "BOOT STATION 1"],
                       "fault": ["FAULT 0 0"], "no_ack": []}
            self.queue.extend(replies[self.result])

    def readline(self):
        return ((self.queue.pop(0) if self.queue else "") + "\n").encode()

    def close(self):
        self.closed = True


class ConveyorTests(unittest.TestCase):
    def test_bounded_move_requires_matching_ack_and_completion(self):
        link = FakeSerial()
        with SerialConveyor("fake", serial_factory=lambda *a, **kw: link) as belt:
            result = belt.move(move_spec(10, 2, 10, 40))
        self.assertEqual(result["pulses_emitted"], 400)
        self.assertEqual(result["position_feedback"], "unavailable")
        self.assertTrue(link.closed)
        self.assertEqual(link.sent[-1], "STOP")

    def test_faults_stop_without_retrying_move(self):
        for mode in ("wrong_count", "unacknowledged", "reset", "fault"):
            link = FakeSerial(result=mode)
            with self.subTest(mode=mode), SerialConveyor("fake", serial_factory=lambda *a, **kw: link) as belt:
                with self.assertRaises(RuntimeError):
                    belt.move(move_spec(10, 2, 10, 40))
                self.assertEqual(sum(s.startswith("MOVE ") for s in link.sent), 1)
                self.assertEqual(link.sent[-1], "STOP")

    def test_execute_cli_rejects_unmeasured_belt_before_serial_import(self):
        run = subprocess.run([sys.executable, str(ROOT / "scripts/station/move_conveyor.py"),
                              "--config", str(ROOT / "configs/station/fixed.example.json"),
                              "--distance-mm", "10", "--speed-mm-s", "2", "--execute", "--port", "fake"],
                             capture_output=True, text=True)
        self.assertEqual(run.returncode, 2)
        self.assertIn("measured belt calibration", run.stderr)

    def test_missing_ack_times_out_and_stops(self):
        link = FakeSerial(result="no_ack")
        with SerialConveyor("fake", serial_factory=lambda *a, **kw: link) as belt:
            ticks = iter(np.arange(0, 20, .1))
            with patch("gripper_station.conveyor.time.monotonic", side_effect=lambda: next(ticks)):
                with self.assertRaisesRegex(TimeoutError, "acknowledge"):
                    belt.move(move_spec(10, 2, 10, 40))
            self.assertEqual(link.sent[-1], "STOP")

    def test_partial_serial_lines_are_reassembled(self):
        link = FakeSerial()
        with SerialConveyor("fake", serial_factory=lambda *a, **kw: link) as belt:
            with patch.object(link, "readline", side_effect=[b"ACK abc", b"12345\n"]):
                self.assertEqual(belt._read(), "")
                self.assertEqual(belt._read(), "ACK abc12345")


if __name__ == "__main__":
    unittest.main()
