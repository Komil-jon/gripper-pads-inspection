"""Checkerboard auto-calibration on a synthetic perspective image with known geometry."""
import importlib.util
from pathlib import Path
import sys
import unittest

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
spec = importlib.util.spec_from_file_location('auto_calibrate', ROOT / 'scripts/station/auto_calibrate.py')
ac = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ac)
from gripper_station.calibration import calibrate  # noqa: E402

PX, SQ = 10, 18


def render(shift_mm=0.0):
    w, h = 10 * SQ * PX, 8 * SQ * PX
    board = np.full((h + 200, w + 200), 255, np.uint8)
    for r in range(8):
        for c in range(10):
            if (r + c) % 2 == 0:
                board[100 + r * SQ * PX:100 + (r + 1) * SQ * PX, 100 + c * SQ * PX:100 + (c + 1) * SQ * PX] = 0
    src = np.float32([[0, 0], [w + 200, 0], [w + 200, h + 200], [0, h + 200]])
    dst = np.float32([[180, 140], [780, 170], [760, 1100], [200, 1060]])
    matrix = cv2.getPerspectiveTransform(src, dst) @ np.float32([[1, 0, 0], [0, 1, shift_mm * PX], [0, 0, 1]])
    image = cv2.warpPerspective(board, matrix, (960, 1280), borderValue=90)
    return cv2.cvtColor(cv2.GaussianBlur(image, (3, 3), 0), cv2.COLOR_GRAY2BGR)


class AutoCalibrationTest(unittest.TestCase):
    def test_mapping_and_belt_travel_from_checkerboard(self):
        grid = ac.detect_board(render(), (9, 7))
        self.assertEqual(grid.shape, (7, 9, 2))
        points = ac.mapping_points(grid, SQ, 'down', [960, 1280], 'synthetic', 'test plane')
        self.assertEqual(len(points['fit']['image_xy_px']) + len(points['check']['image_xy_px']), 63)
        camera = calibrate(points, 0.5)
        self.assertLess(camera['check_max_error_mm'], 0.5)
        start = ac.board_s(grid, camera['homography_px_to_st_mm'])
        moved = ac.board_s(ac.detect_board(render(27), (9, 7)), camera['homography_px_to_st_mm'])
        self.assertAlmostEqual(moved - start, 27.0, delta=0.1)

    def test_travel_direction_sets_sign_of_s(self):
        grid = ac.detect_board(render(), (9, 7))
        _, down, _ = ac.board_st(grid, SQ, 'down')
        _, up, _ = ac.board_st(grid, SQ, 'up')
        xy = grid.reshape(-1, 2)
        lowest = int(np.argmax(xy[:, 1]))  # the corner lowest in the image
        self.assertAlmostEqual(down[lowest, 0], down[:, 0].max())
        self.assertAlmostEqual(up[lowest, 0], 0.0)

    def test_missing_board_returns_none(self):
        self.assertIsNone(ac.detect_board(np.full((200, 200, 3), 128, np.uint8), (9, 7)))


if __name__ == '__main__':
    unittest.main()
