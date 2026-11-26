"""Paper, camera and belt need not be square to each other."""
import copy
import math
from pathlib import Path
import sys
import unittest

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "tests"))
from gripper_station.belt_calibration import align_to_travel  # noqa: E402
from gripper_station.calibration import (camera_pose, correct_parallax, line_offset, project,  # noqa: E402
                                         rotate_mapping, stop_line_from_marks)
from gripper_station.planning import plan_scan  # noqa: E402
from test_station import fixtures  # noqa: E402


def synthetic_camera(foot=(40.0, 10.0), height=350.0, tilt_deg=12.0, yaw_deg=7.0, f=1500.0, size=(1280, 1600)):
    """Pinhole camera above the belt plane (s, t, 0); returns a Studio camera dict."""
    w, h = size
    k = np.array([[f, 0, (w - 1) / 2], [0, f, (h - 1) / 2], [0, 0, 1]])
    a, b = np.radians(tilt_deg), np.radians(yaw_deg)
    # Looking down (-z), tilted about the camera x axis, then turned about the vertical.
    down = np.array([[1, 0, 0], [0, -1, 0], [0, 0, -1.0]])
    tilt = np.array([[1, 0, 0], [0, np.cos(a), -np.sin(a)], [0, np.sin(a), np.cos(a)]])
    yaw = np.array([[np.cos(b), -np.sin(b), 0], [np.sin(b), np.cos(b), 0], [0, 0, 1]])
    rotation = tilt @ down @ yaw.T  # world -> camera
    centre = np.array([foot[0], foot[1], height])
    translation = -rotation @ centre
    belt_to_px = k @ np.c_[rotation[:, 0], rotation[:, 1], translation]
    return {"homography_px_to_st_mm": np.linalg.inv(belt_to_px).tolist(), "image_size_px": list(size)}, belt_to_px


class CameraPoseTests(unittest.TestCase):
    def test_pose_recovered_from_mapping_and_height(self):
        camera, _ = synthetic_camera()
        pose = camera_pose(camera, 350.0)
        np.testing.assert_allclose(pose["foot_st_mm"], [40.0, 10.0], atol=0.5)
        self.assertAlmostEqual(pose["axis_tilt_deg"], 12.0, delta=0.3)
        self.assertAlmostEqual(pose["focal_px"], 1500.0, delta=20)

    def test_parallax_moves_far_side_top_edge_back_towards_the_lens(self):
        pose = {"foot_st_mm": [0.0, 0.0], "height_mm": 350.0}
        # Top edge 10 mm high, truly at s = 60: seen at 60 * 350 / 340.
        seen = np.array([[60 * 350 / 340, 0.0], [-20.0, 0.0]])
        true = correct_parallax(seen, pose, 10.0)
        self.assertAlmostEqual(true[0, 0], 60.0, places=6)
        self.assertEqual(true[1, 0], -20.0)  # facing the camera: bottom edge, unchanged


class TravelAlignmentTests(unittest.TestCase):
    def test_board_motion_at_an_angle_rotates_mapping_onto_travel(self):
        _, station = fixtures()
        config = copy.deepcopy(station)
        angle = math.radians(4.0)  # paper turned 4 deg on the belt
        samples = [{"pulses": 1500 * k, "camera_mm": 10.0 * k, "camera_ds_mm": 10.0 * k * math.cos(angle),
                    "camera_dt_mm": 10.0 * k * math.sin(angle)} for k in (1, 2, 3)]
        result = align_to_travel(config, samples)
        self.assertAlmostEqual(result["measured_deg"], 4.0, places=6)
        before = project([[500, 300], [700, 380]], station["camera"]["homography_px_to_st_mm"])
        after = project([[500, 300], [700, 380]], config["camera"]["homography_px_to_st_mm"])
        # A displacement along the old travel direction is now purely along +s.
        step = np.array([math.cos(angle), math.sin(angle)])
        moved = project([[500, 300]], station["camera"]["homography_px_to_st_mm"])[0] + 10 * step
        rotated = rotate_mapping(np.eye(3), angle) @ np.r_[moved, 1]
        start = rotate_mapping(np.eye(3), angle) @ np.r_[before[0], 1]
        np.testing.assert_allclose(rotated[:2] - start[:2], [10.0, 0.0], atol=1e-9)
        # Distances are unchanged by the rotation.
        self.assertAlmostEqual(np.linalg.norm(before[1] - before[0]), np.linalg.norm(after[1] - after[0]), places=9)

    def test_implausible_sideways_motion_is_refused(self):
        _, station = fixtures()
        samples = [{"pulses": 1500, "camera_mm": 10.0, "camera_ds_mm": 7.0, "camera_dt_mm": 7.0}]
        with self.assertRaises(ValueError):
            align_to_travel(copy.deepcopy(station), samples)


class TiltedStopLineTests(unittest.TestCase):
    def test_tilted_line_is_met_by_the_first_pad_point_without_extra_clearance(self):
        record, station = fixtures()
        config = copy.deepcopy(station)
        config["camera"].update(calibrated=True, check_max_error_mm=.1)
        config["conveyor"]["calibrated"] = True
        square = stop_line_from_marks([[1040, 110], [1040, 610]], config["camera"])
        tilted = stop_line_from_marks([[1060, 110], [1020, 610]], config["camera"])  # about 4.6 deg
        self.assertAlmostEqual(tilted["s_mm"], square["s_mm"], places=6)
        config.setdefault("positioning", {})["stop_line"] = square
        plan_square = plan_scan(record, config)
        config["positioning"]["stop_line"] = tilted
        plan_tilted = plan_scan(record, config)
        g = plan_tilted["geometry"]
        # The gap is the smallest along-belt distance from any pad point to the tilted line.
        point = np.array(g["leading_point_st_mm"])
        line_at_point = tilted["s_mm"] + line_offset(tilted, point[1])
        self.assertAlmostEqual(plan_tilted["positioning"]["gap_to_target_mm"],
                               line_at_point - tilted["clearance_mm"] - point[0], places=6)
        self.assertNotAlmostEqual(plan_tilted["positioning"]["gap_to_target_mm"],
                                  plan_square["positioning"]["gap_to_target_mm"], places=3)


if __name__ == "__main__":
    unittest.main()
