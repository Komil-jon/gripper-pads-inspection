"""Make a randomised positioning-pilot run sheet (default 40 runs).

By default the ten original designs are placed at A/B/C (30 runs) and the two
textured specimens at A-E (10 runs). Each specimen is placed once per placement code; the run order is shuffled
with a recorded seed so the sheet can be regenerated exactly. The sheet is a
printable CSV with empty columns for the operator's independent measurements.
"""
import argparse
import csv
import random
from pathlib import Path

DEFAULT_SPECIMENS = [f'P{n:02d}' for n in range(1, 11)] + ['TEX1', 'TEX2']
PLACEMENTS = {
    'A': 'left of belt centre (t about -1/4 belt width), long axis along travel',
    'B': 'belt centre (t about 0), rotated about 30-45 deg',
    'C': 'right of belt centre (t about +1/4 belt width), long axis across travel',
    'D': 'near the left belt edge (keep a 10 mm gap), rotated about 90 deg to A',
    'E': 'near the right belt edge (keep a 10 mm gap), rotated about 30-45 deg',
}
DEFAULT_PLACEMENTS_FOR = {'TEX1': 'A,B,C,D,E', 'TEX2': 'A,B,C,D,E'}
BLANKS = ['ruler_check', 'specimen_id_entered', 'detected_pads', 'matched_pads', 'motion_outcome',
          'stop_error_mm_signed', 'measurement_method', 'studio_trial_id', 'notes']


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--specimens', nargs='+', default=DEFAULT_SPECIMENS,
                        help='Specimen/design labels, e.g. P01..P10 TEX1 TEX2')
    parser.add_argument('--placements', nargs='+', default=['A', 'B', 'C'], help='Placements for every specimen')
    parser.add_argument('--placements-for', nargs='*', default=[f'{k}={v}' for k, v in DEFAULT_PLACEMENTS_FOR.items()],
                        help='Per-specimen override, e.g. TEX1=A,B,C,D,E')
    parser.add_argument('--ruler-every', type=int, default=4, help='Ruler spot check on every Nth run')
    parser.add_argument('--seed', type=int, required=True, help='Record this number in the logbook')
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    overrides = dict(item.split('=', 1) for item in args.placements_for)
    runs = [(s, p) for s in args.specimens for p in (overrides[s].split(',') if s in overrides else args.placements)]
    random.Random(args.seed).shuffle(runs)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open('w', newline='') as stream:
        writer = csv.writer(stream)
        writer.writerow(['run', 'specimen', 'placement', 'placement_description', 'seed'] + BLANKS)
        for index, (specimen, placement) in enumerate(runs, 1):
            ruler = 'YES' if index % args.ruler_every == 0 else ''
            writer.writerow([index, specimen, placement, PLACEMENTS.get(placement, ''), args.seed, ruler] + [''] * (len(BLANKS) - 1))
    print(f'{len(runs)} runs written to {args.output} (seed {args.seed})')


if __name__ == '__main__':
    main()
