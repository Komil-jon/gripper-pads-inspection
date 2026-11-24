"""Click calibration targets on a held camera frame and save their pixel centres.

Open the exact frame Studio held (same camera, resolution and crop as positioning
will use). Left-click near each X-corner target in the order you will measure them;
the click is refined to the corner with sub-pixel accuracy. Keys: u = undo last,
s = save, q = save and quit, + / - = zoom. The output is the Studio mapping JSON
with image_xy_px filled and belt_st_mm left EMPTY for your ruler measurements.
Mark which points are fit and which are check points before fitting.
"""
import argparse
import json
from pathlib import Path

import cv2
import numpy as np


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('image', type=Path, help='Held frame saved from Studio (source image)')
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--calibration-id', required=True, help='e.g. phone-wifi-35cm-2026-11-25')
    parser.add_argument('--window', type=int, default=9, help='Corner refinement half-window (px)')
    args = parser.parse_args()
    image = cv2.imread(str(args.image))
    if image is None:
        parser.error('Cannot read image')
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY).astype(np.float32)
    h, w = gray.shape
    points, zoom = [], [min(1.0, 1200 / max(h, w))]
    criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 50, 0.01)

    def redraw():
        shown = image.copy()
        for i, (x, y) in enumerate(points, 1):
            cv2.drawMarker(shown, (round(x), round(y)), (0, 0, 255), cv2.MARKER_CROSS, 18, 1)
            cv2.putText(shown, str(i), (round(x) + 6, round(y) - 6), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 255), 1)
        cv2.imshow('pick', cv2.resize(shown, None, fx=zoom[0], fy=zoom[0], interpolation=cv2.INTER_AREA))

    def click(event, x, y, *_):
        if event != cv2.EVENT_LBUTTONDOWN:
            return
        guess = np.array([[[x / zoom[0], y / zoom[0]]]], np.float32)
        refined = cv2.cornerSubPix(gray, guess, (args.window, args.window), (-1, -1), criteria)[0, 0]
        if np.linalg.norm(refined - guess[0, 0]) > args.window:
            print('Refinement moved too far; click closer to the target centre.')
            return
        points.append([float(refined[0]), float(refined[1])])
        print(f'{len(points)}: x={refined[0]:.2f}, y={refined[1]:.2f}')
        redraw()

    def save():
        value = {'calibration_id': args.calibration_id, 'image_size_px': [w, h],
                 'valid_roi_xyxy_px': [0, 0, w - 1, h - 1],
                 'plane_description': 'FILL IN: plane (belt / pad-top height in mm), camera, mount height, date',
                 'picked_points_in_click_order': [{'n': i, 'image_xy_px': p, 'target_id': '', 'role': 'fit or check',
                                                   'belt_st_mm': None} for i, p in enumerate(points, 1)],
                 'fit': {'image_xy_px': [], 'belt_st_mm': []}, 'check': {'image_xy_px': [], 'belt_st_mm': []}}
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(value, indent=1) + '\n')
        print(f'Saved {len(points)} points to {args.output}')

    cv2.namedWindow('pick', cv2.WINDOW_AUTOSIZE)
    cv2.setMouseCallback('pick', click)
    redraw()
    while True:
        key = cv2.waitKey(50) & 0xFF
        if key == ord('u') and points:
            points.pop(); redraw()
        elif key in (ord('+'), ord('=')):
            zoom[0] *= 1.25; redraw()
        elif key == ord('-'):
            zoom[0] /= 1.25; redraw()
        elif key == ord('s'):
            save()
        elif key == ord('q'):
            save(); break
    cv2.destroyAllWindows()


if __name__ == '__main__':
    main()
