"""One-click station setup: connect the Arduino and calibrate camera + belt.

The steps are the same as the separate Calibration-tab tools (same checkerboard
detection, same fit/check limit, same camera-measured belt moves); this module only
chains them so an operator can press one button with the board on the belt.
"""
from copy import deepcopy
import time

def auto_camera_points(studio, payload):
    """Checkerboard corners in the held frame -> fit/check points for calibrate()."""
    import numpy as np
    from datetime import datetime, timezone
    from .checkerboard import DIRECTIONS, detect_board, mapping_points
    bar = float(payload.get('measured_bar_mm', 0))
    square = float(payload.get('square_mm', 18))
    travel = payload.get('travel')
    limit = float(payload.get('max_error_mm', 0))
    if not 95 <= bar <= 105:
        raise ValueError('Measure the printed 100 mm bar with a ruler (95-105 mm); reprint at 100% if it is outside')
    if travel not in DIRECTIONS:
        raise ValueError('Choose the direction the belt moves in the picture')
    if not 0 < square <= 100 or not 0 < limit <= 10:
        raise ValueError('Invalid square size or pass limit')
    inner = tuple(int(v) for v in str(payload.get('inner', '9x7')).lower().split('x'))
    image = np.asarray(studio.frame.convert('RGB'))[:, :, ::-1].copy()
    grid = detect_board(image, inner)
    if grid is None:
        raise ValueError(f'Checkerboard not found ({inner[0]} x {inner[1]} inner corners). Keep the whole board in view, flat and without glare, then Capture & hold again')
    square_used = square * bar / 100.0
    width, height = studio.frame.size
    description = str(payload.get('plane') or 'checkerboard on the belt')[:200]
    points = mapping_points(grid, square_used, travel, [width, height],
                            str(payload.get('calibration_id') or f'auto-{datetime.now(timezone.utc):%Y%m%d-%H%M%S}')[:80],
                            f'{description}; checkerboard {square_used:.4f} mm squares (printed {square:g} mm, bar {bar:g} mm); '
                            'fit/check = alternate corners')
    auto = {'method': 'checkerboard', 'corners': int(grid.shape[0] * grid.shape[1]), 'inner': list(inner),
            'square_mm_used': square_used, 'measured_bar_mm': bar, 'travel_in_image': travel,
            'board_region_xyxy_px': [float(v) for v in (*grid.reshape(-1, 2).min(0), *grid.reshape(-1, 2).max(0))],
            'note': 'Accuracy is verified only inside board_region; place pads there or recalibrate elsewhere.'}
    return points, auto


def apply_camera_points(studio, points, max_error_mm, auto=None, from_operation=False):
    from .calibration import calibrate
    if points['image_size_px'] != list(studio.frame.size):
        raise ValueError('Calibration must match the held stream resolution')
    config = deepcopy(studio.config)
    kept = {k: config['camera'][k] for k in ('mount_height_mm',) if k in config['camera']}  # physical, not part of the mapping
    config['camera'] = {**calibrate(points, float(max_error_mm)), **kept}
    if auto:
        config['camera']['auto_calibration'] = auto
    if studio.phone:
        config['camera']['input_source'] = 'phone:' + str(studio.state['camera'].get('camera_id'))
    config.setdefault('positioning', {})['stop_line'] = None
    studio.update_config(config, from_operation=from_operation)
    from .belt_calibration import append_history
    camera = config['camera']
    append_history(studio, 'camera', {k: camera.get(k) for k in ('calibration_id', 'check_max_error_mm', 'check_rms_error_mm',
                                                                  'image_size_px', 'auto_calibration', 'input_source',
                                                                  'homography_px_to_st_mm', 'valid_roi_xyxy_px')})
    return config['camera']


ARDUINO_HINTS = ('usbserial', 'usbmodem', 'ttyacm', 'ttyusb', 'wchusbserial', 'arduino', 'ch340')


def connect_arduino(studio, port=None):
    """Switch to hardware mode and connect the only Arduino-like port (or the given one)."""
    if studio.conveyor:
        return
    if studio.state['mode'] != 'hardware':
        studio.set_mode('hardware')
    ports = studio.ports()
    if port:
        chosen = port
    else:
        likely = [p['device'] for p in ports
                  if any(h in (p['device'] + ' ' + str(p.get('description', ''))).lower() for h in ARDUINO_HINTS)]
        if len(likely) != 1:
            names = ', '.join(p['device'] for p in ports) or 'none'
            raise ValueError(('No Arduino port found' if not likely else 'Several possible Arduino ports') +
                             f'; choose it under Device connections (ports: {names})')
        chosen = likely[0]
    studio.connect_conveyor(chosen)


def calibrate_all(studio, payload):
    """Capture, calibrate the camera from the board, then measure the belt (resumable)."""
    from . import belt_calibration
    if not studio.state['camera'].get('connected'):
        raise ValueError('Connect the camera first')
    if studio.conveyor is None:
        raise ValueError('Connect the Arduino first')
    resuming = studio.state.get('belt_calibration', {}).get('status') in ('needs_reposition', 'running')
    if not resuming:
        image = studio._capture_for_position(time.monotonic())
        studio.inspect(image, 'camera_capture')
        points, auto = auto_camera_points(studio, payload)
        camera = apply_camera_points(studio, points, float(payload.get('max_error_mm', 1.0)), auto, from_operation=True)
        studio.event('Camera calibrated', f'check error max {camera["check_max_error_mm"]:.2f} mm, '
                     f'RMS {camera["check_rms_error_mm"]:.2f} mm', 'success')
        with studio.lock:
            studio.state['belt_calibration'] = belt_calibration.empty_state()
    belt_calibration.measure(studio, {'square_mm': float(payload.get('square_mm', 18)) * float(payload.get('measured_bar_mm', 100)) / 100})
