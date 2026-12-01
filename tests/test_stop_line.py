import copy
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "tests"))
from gripper_station.calibration import stop_line_from_marks, mapping_fingerprint
from gripper_station.planning import plan_scan
from gripper_station.acquisition import simulate_scan
from gripper_station.studio import Studio
from test_station import fixtures
from test_studio import FakePipeline, FakeBelt


def with_line(station, x=1040):
    config = copy.deepcopy(station)
    config["camera"].update(calibrated=True, check_max_error_mm=.1)
    config["conveyor"]["calibrated"] = True
    config.setdefault("positioning", {})["stop_line"] = stop_line_from_marks([[x, 110], [x, 610]], config["camera"])
    return config


class StopLinePlanningTests(unittest.TestCase):
    def test_two_side_marks_use_existing_plane_and_preserve_calibration_state(self):
        _, station = fixtures()
        line = stop_line_from_marks([[1040, 110], [1040, 610]], station["camera"])
        self.assertFalse(line["calibrated"])
        self.assertAlmostEqual(line["s_mm"], 80)
        self.assertEqual(line["t_range_mm"], [-50, 50])
        self.assertEqual(line["camera_mapping_sha256"], mapping_fingerprint(station["camera"]))

    def test_marks_must_span_belt_and_be_transverse(self):
        _, station = fixtures()
        for marks in ([[[1040, 110]]], [[1040, 110], [1040, 111]], [[1040, 110], [850, 610]], [[-1, 110], [1040, 610]]):
            with self.subTest(marks=marks), self.assertRaises(ValueError):
                stop_line_from_marks(marks, station["camera"])

    def test_hand_tilt_needs_no_extra_clearance(self):
        _, station = fixtures()
        camera = {**station["camera"], "check_max_error_mm": 0.27}
        marks = [[1040, 110], [1000, 610]]  # 8 mm along the belt over 100 mm across (about 4.6 deg)
        line = stop_line_from_marks(marks, camera, clearance_mm=1.0, tolerance_mm=.5)
        self.assertAlmostEqual(line["tilt_mm"], 8.0, places=3)
        self.assertAlmostEqual(line["s_mm"], 76.0, places=3)
        with self.assertRaises(ValueError) as refused:
            stop_line_from_marks(marks, camera, clearance_mm=.7, tolerance_mm=.5)
        self.assertIn("set at least", str(refused.exception))

    def test_faster_approach_stops_before_line_then_scans_at_steady_speed(self):
        record, station = fixtures()
        station = with_line(station)
        plan = plan_scan(record, station)
        self.assertGreater(plan["position_move"]["speed_mm_s"], plan["scan_move"]["speed_mm_s"])
        self.assertLessEqual(plan["positioning"]["leading_after_move_mm"], 78)
        self.assertLess(78, plan["positioning"]["stop_line_s_mm"])
        self.assertGreater(plan["scan_window_distance_mm"][0], plan["scan_move"]["speed_mm_s"]**2/(2*plan["scan_move"]["acceleration_mm_s2"]))
        with tempfile.TemporaryDirectory() as directory:
            simulate_scan(plan, Path(directory)/"scan")
            profiles = [json.loads(line) for line in (Path(directory)/"scan/profiles.jsonl").read_text().splitlines()]
            positions = [p["belt_travel_mm"] for p in profiles if p["inside_scan_window"]]
            np.testing.assert_allclose(np.diff(positions), plan["nominal_spacing_mm"], atol=1e-8)

    def test_rounding_never_commands_beyond_stop_target(self):
        record, station = fixtures()
        plan = plan_scan(record, with_line(station, 1025.0625))
        end = plan["geometry"]["s_max_mm"] + plan["position_move"]["distance_mm"]
        self.assertLessEqual(end, plan["positioning"]["target_leading_s_mm"])
        self.assertLess(plan["positioning"]["target_leading_s_mm"] - end, 1/station["conveyor"]["pulses_per_mm"])

    def test_mapping_changes_and_insufficient_run_in_are_rejected(self):
        record, station = fixtures()
        changed = with_line(station)
        changed["camera"]["homography_px_to_st_mm"][0][2] += 1
        with self.assertRaisesRegex(ValueError, "different camera mapping"):
            plan_scan(record, changed)
        measured = with_line(station, 1135)
        measured["scan"]["laser_line_measured"] = True
        with self.assertRaisesRegex(ValueError, "too close to the laser"):
            plan_scan(record, measured)
        # Laser not measured yet: positioning is still planned, scanning carries the reason.
        plan = plan_scan(record, with_line(station, 1135))
        self.assertIsNone(plan["scan_move"])
        self.assertIn("too close to the laser", plan["scan_error"])
        self.assertGreaterEqual(plan["position_move"]["distance_mm"], 0)

    def test_pad_outside_line_span_or_past_boundary_is_rejected(self):
        record, station = fixtures()
        # 17.9 mm past the target: planned as a reverse (backed off, then re-approached) ...
        config = with_line(station, 500)
        plan = plan_scan(record, config)
        self.assertAlmostEqual(plan["positioning"]["beyond_target_mm"], 17.9, places=1)
        self.assertLess(plan["positioning"]["gap_to_target_mm"], 0)
        with self.assertRaisesRegex(ValueError, "stop boundary"):
            plan_scan(record, config, positioned=True)  # never "at the line" while past it
        # ... 37.9 mm past is beyond the reverse limit, and reversing can be switched off.
        with self.assertRaisesRegex(ValueError, "reverse limit"):
            plan_scan(record, with_line(station, 400))
        config["positioning"]["allow_reverse"] = False
        with self.assertRaisesRegex(ValueError, "stop boundary"):
            plan_scan(record, config)
        config = with_line(station)
        config["positioning"]["stop_line"]["t_range_mm"] = [20, 50]
        with self.assertRaisesRegex(ValueError, "outside the two"):
            plan_scan(record, config)


class CameraGuidedPositionTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.pipeline = FakePipeline()
        self.studio = Studio(output=self.temporary.name, pipeline_factory=lambda:self.pipeline)
        self.studio.set_mode("hardware")
        _, config = fixtures()
        self.studio.config = with_line(config)
        self.studio.config["positioning"]["settle_time_s"] = 0
        self.studio.config["positioning"]["method"] = "iterative"  # these tests cover the iterative mode
        self.studio.state["camera"]["connected"] = True
        self.image = Image.new("RGB", (1280,720))
        self.studio.inspect(self.image, "camera_capture")

    def tearDown(self):
        self.studio.close()
        self.temporary.cleanup()

    def belt(self, multiplier=1):
        pipeline = self.pipeline
        class Belt(FakeBelt):
            distance = 0
            def move(inner, spec, **kwargs):
                result = super().move(spec, **kwargs)
                inner.distance += spec["distance_mm"] * multiplier
                pipeline.offset_x = int(round(inner.distance/.2))
                return result
        return Belt()

    def test_camera_feedback_uses_fast_then_fine_moves_and_checks_boundary(self):
        belt = self.studio.conveyor = self.belt()
        with patch.object(self.studio, "_capture_for_position", return_value=self.image):
            self.studio.position()
        self.assertEqual(self.studio.state["positioning"]["status"], "at_line")
        self.assertGreater(len(belt.moves), 1)
        self.assertEqual(belt.moves[0]["speed_mm_s"], 10)
        self.assertEqual(belt.moves[-1]["speed_mm_s"], 2)
        self.assertIsNotNone(self.studio.positioned_plan)
        plan = self.studio.positioned_plan
        self.assertLess(plan["geometry"]["s_max_mm"], plan["positioning"]["stop_line_s_mm"])
        self.assertEqual(plan["position_move"]["pulses"], 0)
        # The trial keeps every move: approach first, then corrections, with timings.
        log = self.studio.state["positioning"]
        self.assertEqual(len(log["steps"]), len(belt.moves))
        self.assertEqual(log["steps"][0]["kind"], "approach")
        self.assertTrue(all(st["kind"] == "correction" for st in log["steps"][1:]))
        self.assertEqual(log["corrections"], len(belt.moves) - 1)
        self.assertAlmostEqual(log["travel_commanded_mm"], sum(m["distance_mm"] for m in belt.moves))
        for key in ("gap_before_mm", "commanded_mm", "pulses", "speed_mm_s", "move_s", "measured_progress_mm", "gap_after_mm"):
            self.assertIn(key, log["steps"][0])
        self.assertGreaterEqual(log["total_s"], log["move_time_s"])

    def test_belt_running_long_on_the_approach_still_stops_before_the_line(self):
        # On the station the belt travelled 1-2 % further than commanded over 240 mm.
        belt = self.studio.conveyor = self.belt(multiplier=1.03)
        with patch.object(self.studio, "_capture_for_position", return_value=self.image):
            self.studio.position()
        log = self.studio.state["positioning"]
        self.assertEqual(log["status"], "at_line")
        self.assertLessEqual(self.studio.state["positioning"]["camera_stop_error_mm"], .5)
        if log["steps"][0]["gap_before_mm"] > 50:
            self.assertGreater(self.studio.approach_gain, 1.0)  # learnt for the next pad

    def test_pad_past_the_line_is_backed_off_then_reapproached_forward(self):
        pipeline = self.pipeline
        class Belt(FakeBelt):
            can_reverse, distance = True, 0
            def move(inner, spec, **kwargs):
                result = super().move(spec, **kwargs)
                if spec.get("direction") == "reverse":
                    inner.distance -= spec["distance_mm"]
                else:  # forward moves overshoot by 12 %
                    inner.distance += spec["distance_mm"] * 1.12
                pipeline.offset_x = int(round(inner.distance / .2))
                return result
        self.studio.conveyor = Belt()
        with patch.object(self.studio, "_capture_for_position", return_value=self.image):
            self.studio.position()
        log = self.studio.state["positioning"]
        kinds = [st["kind"] for st in log["steps"]]
        self.assertEqual(log["status"], "at_line")
        self.assertIn("reverse", kinds)
        self.assertNotEqual(kinds[-1], "reverse")  # the final move is forward
        self.assertLessEqual(abs(log["camera_stop_error_mm"]), .5)

    def test_old_firmware_without_reverse_reports_the_overshoot(self):
        belt = self.studio.conveyor = self.belt(multiplier=1.12)
        with patch.object(self.studio, "_capture_for_position", return_value=self.image):
            with self.assertRaisesRegex(ValueError, "cannot reverse"):
                self.studio.position()

    def test_no_visual_movement_stops_without_blind_retry(self):
        belt = self.studio.conveyor = self.belt(multiplier=0)
        with patch.object(self.studio, "_capture_for_position", return_value=self.image):
            with self.assertRaisesRegex(ValueError, "did not confirm forward"):
                self.studio.position()
        self.assertEqual(len(belt.moves), 1)
        self.assertIsNone(self.studio.positioned_plan)

    def test_boundary_crossing_blocks_further_moves_and_scan(self):
        belt = self.studio.conveyor = self.belt(multiplier=1.3)
        with patch.object(self.studio, "_capture_for_position", return_value=self.image):
            with self.assertRaises(ValueError):
                self.studio.position()
        self.assertEqual(len(belt.moves), 1)
        self.assertIsNone(self.studio.positioned_plan)
        self.assertEqual(self.studio.state["positioning"]["status"], "verification_failed")

    def test_missing_fresh_frame_prevents_any_move(self):
        belt = self.studio.conveyor = self.belt()
        with patch.object(self.studio, "_capture_for_position", side_effect=ValueError("No fresh camera frame")):
            with self.assertRaisesRegex(ValueError, "No fresh"):
                self.studio.position()
        self.assertEqual(len(belt.moves), 0)

    def test_new_capture_clears_previous_position_verification(self):
        self.studio.conveyor = self.belt()
        with patch.object(self.studio, "_capture_for_position", return_value=self.image):
            self.studio.position()
        self.assertEqual(self.studio.state["positioning"]["status"], "at_line")
        self.studio.inspect(self.image, "camera_capture")
        self.assertIsNone(self.studio.positioned_plan)
        self.assertEqual(self.studio.state["positioning"]["status"], "not_positioned")

    def test_simulation_scan_does_not_repeat_completed_positioning(self):
        self.studio.state["camera"]["connected"] = False
        self.studio.set_mode("simulation")
        self.studio.demo()
        original = copy.deepcopy(self.studio.plan)
        with patch.object(self.studio, "animate_move"):
            self.studio.position()
            at_line = self.studio.state["conveyor"]["position_mm"]
            self.studio.cycle()
        self.assertAlmostEqual(at_line, original["position_move"]["distance_mm"])
        self.assertAlmostEqual(self.studio.state["conveyor"]["position_mm"], at_line+original["scan_move"]["distance_mm"])
        manifest = json.loads((self.studio.run_folder(self.studio.state["run_id"])/"manifest.json").read_text())
        self.assertTrue(manifest["position_already_completed"])


class LookThenMoveTests(unittest.TestCase):
    """The report's method: centre under the lens, measure there, one final move, check photo only."""

    def setUp(self):
        CameraGuidedPositionTests.setUp(self)
        self.studio.config["positioning"]["method"] = "look_then_move"

    def tearDown(self):
        CameraGuidedPositionTests.tearDown(self)

    belt = CameraGuidedPositionTests.belt

    def run_with_camera_at(self, camera_s, belt):
        self.studio.conveyor = belt
        with patch.object(self.studio, "_capture_for_position", return_value=self.image), \
             patch.object(self.studio, "_camera_point_s", return_value=(camera_s, "test")):
            self.studio.position()
        return self.studio.state["positioning"]

    def test_centre_under_lens_then_one_gentle_final_move(self):
        log = self.run_with_camera_at(40.0, self.belt())
        self.assertEqual(log["status"], "at_line")
        self.assertEqual([st["kind"] for st in log["steps"]], ["centre", "final"])
        self.assertAlmostEqual(log["steps"][0]["commanded_mm"], 40.1, delta=0.05)   # leading edge to the lens point
        self.assertEqual(log["steps"][1]["acceleration_mm_s2"], 4.0)               # gentle ramps on the final move
        self.assertEqual([ph["photo"] for ph in log["photos"]], ["photo_1", "photo_2", "check_after_final"])
        self.assertLessEqual(abs(log["camera_stop_error_mm"]), 0.5)

    def test_final_move_covers_exactly_the_gap_measured_under_the_lens(self):
        self.studio.approach_gain = 1.013  # a ratio learnt earlier must not shorten the final move
        log = self.run_with_camera_at(60.0, self.belt())
        final = [st for st in log["steps"] if st["kind"] == "final"][0]
        self.assertAlmostEqual(final["commanded_mm"], log["measured_gap_mm"], delta=1 / 40)  # one pulse
        self.assertEqual(len(log["steps"]), 2)  # no correction after the final move
        self.assertLessEqual(abs(log["camera_stop_error_mm"]), 0.5)

    def test_pad_already_past_the_target_is_backed_off_then_moved_forward_once(self):
        pipeline = self.pipeline

        class Belt(FakeBelt):
            can_reverse, distance = True, 0
            def move(inner, spec, **kwargs):
                result = super().move(spec, **kwargs)
                inner.distance += -spec["distance_mm"] if spec.get("direction") == "reverse" else spec["distance_mm"] * 1.12
                pipeline.offset_x = int(round(inner.distance / .2))
                return result
        log = self.run_with_camera_at(75.0, Belt())  # centring overshoots the target by 12 %
        kinds = [st["kind"] for st in log["steps"]]
        self.assertEqual(kinds, ["centre", "reverse", "final"])
        self.assertEqual(log["status"], "at_line")


class MoveLimitTests(unittest.TestCase):
    def test_full_speed_never_rounds_above_the_limit(self):
        # 26 Nov calibration: 147.1597 pulses/mm, limit 10.75 mm/s -> 1581.97 pulses/s.
        studio = Studio(output=tempfile.mkdtemp())
        try:
            studio.config["conveyor"].update(pulses_per_mm=147.15973473178238, position_speed_mm_s=10.75,
                                             acceleration_mm_s2=10, max_cycle_travel_mm=300)
            spec = studio.make_move(227.0, 10.75)
            self.assertLessEqual(spec["speed_mm_s"], 10.75)
            self.assertEqual(spec["rate_pulses_s"], 1581)
            with self.assertRaisesRegex(ValueError, "travel limit of 300"):
                studio.make_move(320.0, 10.75)
            self.assertAlmostEqual(studio.make_move(320.0, 10.75, max_distance=360)["distance_mm"], 320.0, places=2)
        finally:
            studio.close()


if __name__ == "__main__":
    unittest.main()
