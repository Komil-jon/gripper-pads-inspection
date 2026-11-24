"""Checkerboard detection and belt coordinates for automatic camera calibration.

Shared by Studio's Auto-calibrate camera button and scripts/station/auto_calibrate.py.
Fit and check points come from alternate corners (checker parity), so the
independent check covers the whole board; the fit itself and the acceptance
limit stay in gripper_station.calibration.calibrate.
"""
import cv2
import numpy as np

from .calibration import project

DIRECTIONS = {'up': (0, -1), 'down': (0, 1), 'left': (-1, 0), 'right': (1, 0)}


def detect_board(image_bgr, inner):
    """Return (rows, cols, 2) sub-pixel inner corners, or None."""
    cols, rows = inner
    gray = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2GRAY)
    found, corners = cv2.findChessboardCornersSB(gray, (cols, rows), flags=cv2.CALIB_CB_EXHAUSTIVE + cv2.CALIB_CB_ACCURACY)
    if not found:
        found, corners = cv2.findChessboardCorners(gray, (cols, rows), flags=cv2.CALIB_CB_ADAPTIVE_THRESH + cv2.CALIB_CB_NORMALIZE_IMAGE)
        if not found:
            return None
        corners = cv2.cornerSubPix(gray, corners, (7, 7), (-1, -1), (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 50, 0.01))
    return corners.reshape(rows, cols, 2).astype(float)


def board_st(grid, square_mm, travel):
    """Belt coordinates (mm) of every corner: s along `travel` (image direction), t to its right.

    Returns (image_xy (N,2), st (N,2), parity (N,)). The origin is the corner
    furthest upstream/left; only differences matter for positioning.
    """
    rows, cols, _ = grid.shape
    travel = np.asarray(DIRECTIONS[travel], float)
    right = np.array([-travel[1], travel[0]])  # 90 deg clockwise in image coordinates (y down)
    col_axis = np.mean(grid[:, 1:] - grid[:, :-1], axis=(0, 1))
    row_axis = np.mean(grid[1:] - grid[:-1], axis=(0, 1))
    i, j = np.meshgrid(np.arange(rows), np.arange(cols), indexing='ij')
    if abs(col_axis @ travel) / np.linalg.norm(col_axis) >= abs(row_axis @ travel) / np.linalg.norm(row_axis):
        s_index, t_index = j * np.sign(col_axis @ travel), i * np.sign(row_axis @ right)
    else:
        s_index, t_index = i * np.sign(row_axis @ travel), j * np.sign(col_axis @ right)
    s = (s_index - s_index.min()) * square_mm
    t = (t_index - t_index.min()) * square_mm
    return grid.reshape(-1, 2), np.stack([s.ravel(), t.ravel()], 1), ((i + j) % 2).ravel()


def mapping_points(grid, square_mm, travel, image_size, calibration_id, plane):
    xy, st, parity = board_st(grid, square_mm, travel)
    fit, check = parity == 0, parity == 1
    # Pads travel across most of the frame, so the whole frame (minus a border) is
    # usable; the board area where the mapping was actually checked is reported
    # separately as the verified region.
    margin = 10
    roi = [margin, margin, int(image_size[0]) - 1 - margin, int(image_size[1]) - 1 - margin]
    verified = [float(v) for v in (*xy.min(0), *xy.max(0))]
    return {'calibration_id': calibration_id, 'image_size_px': list(image_size), 'valid_roi_xyxy_px': roi,
            'verified_region_xyxy_px': verified,
            'plane_description': plane,
            'fit': {'image_xy_px': xy[fit].round(3).tolist(), 'belt_st_mm': st[fit].round(4).tolist()},
            'check': {'image_xy_px': xy[check].round(3).tolist(), 'belt_st_mm': st[check].round(4).tolist()}}


def board_s(grid, homography):
    """Mean belt s (mm) of all detected corners under the current mapping."""
    return float(project(grid.reshape(-1, 2), homography)[:, 0].mean())
