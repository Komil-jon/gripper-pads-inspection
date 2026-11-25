"""Draft reference boxes/outlines for owner review in Studio → Field tests.

Drafts are made WITHOUT the trained models (so they cannot simply reproduce the
predictions being evaluated): the dark conveyor belt is found by thresholding,
and the pad is the largest bright region inside the belt's convex hull. The
contact draft is the body outline shrunk inwards; it is a placeholder that must
be redrawn wherever the contact face differs from the silhouette (flanges,
lips, L-shaped designs, visible side walls).

Output is a reference_reviews.json sidecar bound to the original phone ZIP hash.
Nothing is marked as reviewed: every box/body/contact flag is false until the
owner checks it. Negative photos get an empty object list (also unchecked).
"""
import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

import cv2
import numpy as np

SCALE = 4  # analyse at 750 x 1000, write polygons in full-resolution pixels


def outline(mask, epsilon_fraction=0.003, max_points=400):
    contours, _ = cv2.findContours(mask.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    if not contours:
        return None
    contour = max(contours, key=cv2.contourArea)
    epsilon = epsilon_fraction * cv2.arcLength(contour, True)
    poly = cv2.approxPolyDP(contour, epsilon, True)[:, 0, :]
    while len(poly) > max_points:
        epsilon *= 1.5
        poly = cv2.approxPolyDP(contour, epsilon, True)[:, 0, :]
    return poly


def segment(image_bgr):
    """Return a full-resolution boolean pad mask (or None) and diagnostic notes."""
    h, w = image_bgr.shape[:2]
    small = cv2.resize(image_bgr, (w // SCALE, h // SCALE), interpolation=cv2.INTER_AREA)
    hsv = cv2.cvtColor(small, cv2.COLOR_BGR2HSV)
    value = cv2.GaussianBlur(hsv[:, :, 2], (5, 5), 0)
    split, _ = cv2.threshold(value, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    dark = value < split
    sh, sw = dark.shape
    # Belt strip: longest run of columns that are dark over the lower belt
    # (rows 55-90%, below where pads are placed).
    column = dark[int(0.55 * sh):int(0.9 * sh)].mean(axis=0) > 0.85
    runs, start = [], None
    for x, on in enumerate(list(column) + [False]):
        if on and start is None:
            start = x
        elif not on and start is not None:
            runs.append((x - start, start, x - 1)); start = None
    if not runs or max(runs)[0] < 0.2 * sw:
        return None, 'belt strip not found'
    _, left, right = max(runs)
    # Belt rows: the longest run of rows where most of the strip is dark (the belt
    # can end inside the frame; a pad on it lightens only part of a row).
    rows = dark[:, left:right + 1].mean(axis=1) > 0.6
    # Bridge short gaps where a wide pad lightens most of a row (up to 20% of the height).
    gap = int(0.2 * len(rows))
    on = np.flatnonzero(rows)
    for a, b in zip(on[:-1], on[1:]):
        if 1 < b - a <= gap:
            rows[a:b] = True
    rows = list(rows) + [False]
    best, start = (0, 0, 0), None
    for y, on in enumerate(rows):
        if on and start is None:
            start = y
        elif not on and start is not None:
            best = max(best, (y - start, start, y - 1)); start = None
    _, top, bottom = best
    region = np.zeros(dark.shape, np.uint8)
    region[top + 4:max(top + 5, bottom - 3), left + 4:right - 3] = 1
    belt = dark & (region > 0)
    belt_level = float(np.median(value[belt]))
    bright = ((value > belt_level + 28) & (region > 0)).astype(np.uint8)
    bright = cv2.morphologyEx(bright, cv2.MORPH_CLOSE, np.ones((7, 7), np.uint8))
    bright = cv2.morphologyEx(bright, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    count, labels, stats, _ = cv2.connectedComponentsWithStats(bright)
    if count < 2:
        return None, 'no bright object on belt'
    best = 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))
    if stats[best, cv2.CC_STAT_AREA] < 400:
        return None, 'largest bright object too small'
    mask = (labels == best).astype(np.uint8)
    # Fill internal holes (dark infill/through-holes are drawn as holes by the owner if needed).
    filled = mask.copy()
    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    cv2.drawContours(filled, contours, -1, 1, -1)
    full = cv2.resize(filled, (w, h), interpolation=cv2.INTER_LINEAR) > 0
    return full, f'belt median V {belt_level:.0f}'


def draft(image_bgr):
    h, w = image_bgr.shape[:2]
    mask, note = segment(image_bgr)
    if mask is None:
        return None, note
    body = outline(mask)
    shrink = max(6, int(0.04 * min(np.ptp(body[:, 0]), np.ptp(body[:, 1]))))
    inner = cv2.erode(mask.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * shrink + 1,) * 2))
    contact = outline(inner) if inner.any() else None
    clip = lambda p: [[int(min(max(x, 0), w - 1)), int(min(max(y, 0), h - 1))] for x, y in p]
    body = clip(body)
    xs, ys = [p[0] for p in body], [p[1] for p in body]
    obj = {'bbox_xyxy': [min(xs), min(ys), min(max(xs) + 1, w), min(max(ys) + 1, h)],
           'body_polygons': [body], 'contact_polygons': [clip(contact)] if contact is not None else [],
           'body_reviewed': False, 'contact_reviewed': False,
           'draft_source': 'assistant classical threshold (no trained model); contact = body shrunk %d px' % shrink}
    return obj, note


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--manifest', type=Path, required=True)
    parser.add_argument('--raw', type=Path, required=True)
    parser.add_argument('--source-zip-sha256', required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--preview', type=Path, help='Optional contact sheet of the drafts')
    args = parser.parse_args()
    manifest = json.loads(args.manifest.read_text())
    captures, notes, tiles = {}, {}, []
    for row in manifest['rows']:
        image = cv2.imread(str(args.raw / row['image_file']))
        negative = row['condition'] == 'negative'
        if negative:
            obj, note = None, 'negative photo: no pad expected'
        else:
            obj, note = draft(image)
        condition = 'unknown' if negative else row['condition']
        captures[row['capture_id']] = {
            'condition': condition, 'boxes_reviewed': False,
            'notes': (f'DRAFT trial {row["trial"]} {row["specimen_id"]} ({row["condition"]}). '
                      + ('No pad: confirm the empty label, tick boxes checked. ' if negative else
                         'Check box and body; contact is only the shrunk body - redraw it. ')
                      + f'[{note}]'),
            'objects': [obj] if obj else [], 'draft_source': 'assistant draft, unreviewed',
        }
        notes[row['trial']] = note
        if args.preview:
            shown = image.copy()
            if obj:
                cv2.rectangle(shown, tuple(obj['bbox_xyxy'][:2]), tuple(obj['bbox_xyxy'][2:]), (40, 220, 40), 10)
                cv2.polylines(shown, [np.array(obj['body_polygons'][0])], True, (255, 160, 0), 8)
                if obj['contact_polygons']:
                    cv2.polylines(shown, [np.array(obj['contact_polygons'][0])], True, (220, 0, 220), 8)
                x1, y1, x2, y2 = obj['bbox_xyxy']; m = 250
                shown = shown[max(0, y1 - m):y2 + m, max(0, x1 - m):x2 + m]
            else:
                shown = shown[200:2200, 500:2500]
            shown = cv2.resize(shown, (300, 300))
            cv2.putText(shown, str(row['trial']), (8, 32), cv2.FONT_HERSHEY_SIMPLEX, 1.1, (0, 255, 255), 3)
            tiles.append(shown)
    sidecar = {'source_sha256': args.source_zip_sha256, 'revision': 0, 'declaration': None, 'captures': captures,
               'draft_note': ('Assistant DRAFT references created %s from the original photos with classical '
                              'thresholding only (no trained model). Nothing is checked. Metrics from these drafts are '
                              'provisional until the owner reviews/corrects them in Studio.' % datetime.now(timezone.utc).date())}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(sidecar, indent=1) + '\n')
    if args.preview and tiles:
        while len(tiles) % 10:
            tiles.append(np.zeros_like(tiles[0]))
        sheet = np.vstack([np.hstack(tiles[i:i + 10]) for i in range(0, len(tiles), 10)])
        cv2.imwrite(str(args.preview), sheet, [cv2.IMWRITE_JPEG_QUALITY, 85])
    print(json.dumps(notes, indent=1))


if __name__ == '__main__':
    main()
