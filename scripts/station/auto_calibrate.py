"""Software-assisted station calibration with a printed checkerboard.

  camera  Capture & hold in Studio with the board on the inspection plane. The
          script finds every inner corner, gives each its board position in mm
          (scaled by your one ruler reading of the printed 100 mm bar), fits the
          mapping on half the corners and checks it on the other half (checker
          parity, so both sets cover the board) through Studio's own fit, which
          applies your pre-chosen limit.
  belt    With the camera calibrated and the board lying on the belt, the script
          sends known pulse counts to the Arduino and measures each travel from the
          board corners with the camera. The fitted pulses/mm goes to Studio. It then
          asks for a few ruler readings of real travel (a pad on the belt) as the
          independent check; the camera is not its own reference.

Studio must be running with the camera connected. For `belt`, leave the Arduino
DISCONNECTED in Studio: this script opens the serial port itself.
"""
import argparse
import csv
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import sys
import time
import urllib.request

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'src'))
from gripper_station.calibration import project  # noqa: E402

DIRECTIONS = {'up': (0, -1), 'down': (0, 1), 'left': (-1, 0), 'right': (1, 0)}


# ---------------------------------------------------------------------------
# Geometry (pure functions, unit-tested)
# ---------------------------------------------------------------------------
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
    margin = 0.02 * max(image_size)
    lo, hi = xy.min(0) - margin, xy.max(0) + margin
    roi = [int(max(0, lo[0])), int(max(0, lo[1])), int(min(image_size[0] - 1, hi[0])), int(min(image_size[1] - 1, hi[1]))]
    return {'calibration_id': calibration_id, 'image_size_px': list(image_size), 'valid_roi_xyxy_px': roi,
            'plane_description': plane,
            'fit': {'image_xy_px': xy[fit].round(3).tolist(), 'belt_st_mm': st[fit].round(4).tolist()},
            'check': {'image_xy_px': xy[check].round(3).tolist(), 'belt_st_mm': st[check].round(4).tolist()}}


def board_s(grid, homography):
    """Mean belt s (mm) of all detected corners under the current mapping."""
    return float(project(grid.reshape(-1, 2), homography)[:, 0].mean())


# ---------------------------------------------------------------------------
# Studio client
# ---------------------------------------------------------------------------
class Studio:
    def __init__(self, base):
        self.base = base.rstrip('/')
        page = urllib.request.urlopen(self.base + '/', timeout=10).read().decode()
        self.token = re.search(r'name="station-token" content="([0-9a-f]+)"', page).group(1)

    def get(self, path, raw=False):
        data = urllib.request.urlopen(self.base + path, timeout=30).read()
        return data if raw else json.loads(data)

    def post(self, path, payload):
        request = urllib.request.Request(self.base + path, data=json.dumps(payload).encode(), method='POST',
                                         headers={'Content-Type': 'application/json', 'X-Station-Token': self.token})
        try:
            return json.loads(urllib.request.urlopen(request, timeout=30).read() or b'{}')
        except urllib.error.HTTPError as error:
            raise RuntimeError(json.loads(error.read() or b'{}').get('error', str(error))) from None

    def wait_idle(self, timeout=30):
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            state = self.get('/api/state')
            if not state.get('busy'):
                return state
            time.sleep(0.2)
        raise TimeoutError('Studio stayed busy')

    def hold(self):
        """Capture & hold a fresh frame; return it as BGR."""
        before = self.get('/api/state')['camera'].get('frame_version')
        self.post('/api/camera/capture', {})
        state = self.wait_idle()
        if state['camera'].get('source') != 'camera_capture' or state['camera'].get('frame_version') == before:
            raise RuntimeError('Capture & hold did not produce a new frame (is the camera connected and streaming?)')
        data = np.frombuffer(self.get('/api/frame.jpg?raw=1', raw=True), np.uint8)
        return cv2.imdecode(data, cv2.IMREAD_COLOR)


def save_overlay(image, grid, path, text):
    shown = image.copy()
    if grid is not None:
        cv2.drawChessboardCorners(shown, (grid.shape[1], grid.shape[0]), grid.reshape(-1, 1, 2).astype(np.float32), True)
    cv2.putText(shown, text, (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 255), 2)
    cv2.imwrite(str(path), shown)


# ---------------------------------------------------------------------------
# Commands
# ---------------------------------------------------------------------------
def camera(args, out):
    studio = Studio(args.studio)
    square = args.square_mm * args.measured_bar_mm / 100.0
    image = studio.hold()
    grid = detect_board(image, args.inner)
    save_overlay(image, grid, out / 'camera_board.jpg', 'board found' if grid is not None else 'BOARD NOT FOUND')
    if grid is None:
        sys.exit(f'Checkerboard ({args.inner[0]} x {args.inner[1]} inner corners) not found. See {out / "camera_board.jpg"}: '
                 'whole board visible, flat, not glary?')
    h, w = image.shape[:2]
    points = mapping_points(grid, square, args.travel, [w, h], args.calibration_id,
                            f'{args.plane}; checkerboard {square:.4f} mm squares (printed {args.square_mm} mm, bar measured '
                            f'{args.measured_bar_mm} mm); fit/check = alternate corners; {datetime.now(timezone.utc).date()}')
    (out / 'mapping_points.json').write_text(json.dumps(points, indent=1) + '\n')
    try:
        studio.post('/api/calibration/fit', {'points': points, 'max_error_mm': args.limit_mm})
    except RuntimeError as error:
        sys.exit(f'Studio rejected the mapping: {error}\n(limit {args.limit_mm} mm was fixed before fitting; '
                 'find the cause - board not flat, moved, wrong square size - and repeat. Do not raise the limit.)')
    cam = studio.get('/api/config')['camera']
    result = {'fit_points': len(points['fit']['image_xy_px']), 'check_points': len(points['check']['image_xy_px']),
              'limit_mm': args.limit_mm, 'check_max_error_mm': cam['check_max_error_mm'],
              'check_rms_error_mm': cam['check_rms_error_mm'], 'square_mm_used': square, 'image_size_px': [w, h],
              'mm_per_px_approx': square / float(np.median(np.linalg.norm(np.diff(grid, axis=1), axis=2)))}
    (out / 'camera_result.json').write_text(json.dumps(result, indent=1) + '\n')
    print(json.dumps(result, indent=1))
    print(f'Camera mapping accepted. Files in {out}')


def belt(args, out):
    from gripper_station.conveyor import SerialConveyor
    studio = Studio(args.studio)
    config = studio.get('/api/config')
    if not config['camera'].get('calibrated'):
        sys.exit('Run the camera step first (camera mapping is not calibrated).')
    homography = config['camera']['homography_px_to_st_mm']
    rows = []

    def position(label):
        for attempt in range(3):
            image = studio.hold()
            grid = detect_board(image, args.inner)
            if grid is not None:
                return board_s(grid, homography)
            save_overlay(image, None, out / f'missing_{label}.jpg', 'board not found')
            input('Board not fully visible. Move it back near the start of the view (keep it flat), then press Return: ')
        raise RuntimeError('Board not found three times')

    with SerialConveyor(args.port) as conveyor:
        def move(pulses):
            conveyor.move({'pulses': int(pulses), 'rate_pulses_s': args.rate, 'acceleration_pulses_s2': args.accel})
            time.sleep(args.settle_s)

        # Probe to estimate the scale, then fit runs sized in millimetres.
        start = position('probe0'); move(args.probe_pulses); end = position('probe1')
        if end - start <= 0.5:
            sys.exit(f'Board moved {end - start:.2f} mm for {args.probe_pulses} pulses: check direction (+s), belt drive and --travel.')
        rough = args.probe_pulses / (end - start)
        print(f'Probe: {end - start:.2f} mm for {args.probe_pulses} pulses -> about {rough:.2f} pulses/mm')
        for target_mm in args.fit_mm:
            for repeat in range(args.repeats):
                pulses = max(1, round(target_mm * rough))
                a = position(f'fit_{target_mm}_{repeat}a'); move(pulses); b = position(f'fit_{target_mm}_{repeat}b')
                rows.append({'role': 'fit', 'pulses': pulses, 'camera_mm': b - a})
                print(f'fit {pulses} pulses -> {b - a:.3f} mm (camera)')
        fit = [r for r in rows if r['role'] == 'fit']
        ppm = sum(r['pulses'] for r in fit) / sum(r['camera_mm'] for r in fit)
        residuals = [r['camera_mm'] - r['pulses'] / ppm for r in fit]
        print(f'Fitted {ppm:.4f} pulses/mm; fit residual max {max(map(abs, residuals)):.3f} mm')
        # Independent ruler checks: a pad on the belt, read against a fixed rule.
        for k in range(args.ruler_checks):
            pulses = round(args.ruler_mm * ppm)
            print(f'\nRuler check {k + 1}/{args.ruler_checks}: put a pad on the belt, square against its front face.')
            before = float(input('  Ruler reading BEFORE (mm): '))
            move(pulses)
            after = float(input('  Ruler reading AFTER (mm): '))
            rows.append({'role': 'ruler_check', 'pulses': pulses, 'ruler_mm': after - before,
                         'predicted_mm': pulses / ppm, 'error_mm': (after - before) - pulses / ppm})
            print(f'  ruler {after - before:.2f} mm vs predicted {pulses / ppm:.2f} mm')
    samples = [{'pulses': r['pulses'], 'actual_mm': round(r['camera_mm'], 4), 'measured_by': 'camera_checkerboard'} for r in fit]
    studio.post('/api/calibration/belt', {'samples': samples})
    checks = [r for r in rows if r['role'] == 'ruler_check']
    result = {'pulses_per_mm': ppm, 'fit_runs': len(fit), 'fit_residual_max_mm': max(map(abs, residuals)),
              'ruler_checks': len(checks),
              'ruler_error_mm': [round(r['error_mm'], 3) for r in checks],
              'ruler_error_percent': [round(100 * r['error_mm'] / r['predicted_mm'], 2) for r in checks],
              'note': 'Fit uses camera-measured travel of the board; ruler checks on a pad are the independent validation.'}
    with (out / 'belt_runs.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=sorted({k for r in rows for k in r}))
        writer.writeheader(); writer.writerows(rows)
    (out / 'belt_result.json').write_text(json.dumps(result, indent=1) + '\n')
    print(json.dumps(result, indent=1))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--studio', default='http://127.0.0.1:8771')
    parser.add_argument('--inner', default='9x7', help='Inner corners cols x rows (10x8 squares -> 9x7)')
    parser.add_argument('--square-mm', type=float, default=18, help='Printed square size')
    parser.add_argument('--measured-bar-mm', type=float, required=True, help='Your ruler reading of the printed 100 mm bar')
    parser.add_argument('--travel', choices=list(DIRECTIONS), default='down', help='Direction the belt moves IN THE IMAGE')
    parser.add_argument('--output', type=Path, default=ROOT / 'outputs/station/calibration')
    sub = parser.add_subparsers(dest='command', required=True)
    c = sub.add_parser('camera')
    c.add_argument('--limit-mm', type=float, required=True, help='Acceptance limit, chosen BEFORE fitting')
    c.add_argument('--calibration-id', required=True)
    c.add_argument('--plane', required=True, help='e.g. "board on 12 mm spacers (pad-top plane), phone 35 cm"')
    b = sub.add_parser('belt')
    b.add_argument('--port', required=True)
    b.add_argument('--probe-pulses', type=int, default=400)
    b.add_argument('--fit-mm', type=float, nargs='+', default=[15, 30, 45])
    b.add_argument('--repeats', type=int, default=3)
    b.add_argument('--ruler-checks', type=int, default=2)
    b.add_argument('--ruler-mm', type=float, default=60)
    b.add_argument('--rate', type=int, default=200)
    b.add_argument('--accel', type=int, default=400)
    b.add_argument('--settle-s', type=float, default=0.5)
    args = parser.parse_args()
    args.inner = tuple(int(v) for v in args.inner.lower().split('x'))
    if not 95 <= args.measured_bar_mm <= 105:
        parser.error('--measured-bar-mm should be close to 100; reprint at 100% scale')
    out = args.output / datetime.now().strftime('%Y%m%d_%H%M%S')
    out.mkdir(parents=True, exist_ok=True)
    camera(args, out) if args.command == 'camera' else belt(args, out)


if __name__ == '__main__':
    main()
