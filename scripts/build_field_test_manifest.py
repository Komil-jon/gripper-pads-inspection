"""Write the specimen manifest for an offline phone field test.

The phone export can record a placeholder specimen for every photo, so the
owner-confirmed specimen plan is applied here by capture order (trial_index,
cross-checked against strictly increasing capture timestamps). Original images
are never modified; each row carries the image SHA-256 recomputed from disk and
compared with the phone metadata.

Plan file format (JSON): {"session": ..., "camera_height_cm": ..., "groups": [
  {"trials": [first, last], "material": ..., "prefix": ..., "pads": [...],
   "condition": "intact"|"damaged"|"negative", "note": ...}, ...]}
"""
import argparse
import csv
import hashlib
import json
from pathlib import Path

FIELDS = ['trial', 'capture_id', 'image_file', 'image_sha256', 'captured_at_utc',
          'specimen_id', 'material', 'pad_id', 'condition', 'expected_pads',
          'repeat_index', 'physical_specimen_count_contribution', 'app_recorded_specimen',
          'app_recorded_condition', 'phone_tilt_deg', 'note']


def sha256(path):
    digest = hashlib.sha256()
    with open(path, 'rb') as stream:
        for block in iter(lambda: stream.read(1 << 20), b''):
            digest.update(block)
    return digest.hexdigest()


def expand(plan):
    """Return {trial: (material, prefix, pad, condition, note)} from the plan groups."""
    rows = {}
    for group in plan['groups']:
        first, last = group['trials']
        trials = list(range(first, last + 1))
        pads = group.get('pads') or [None] * len(trials)
        if len(pads) != len(trials):
            raise ValueError(f'Group {group} lists {len(pads)} pads for {len(trials)} trials')
        for trial, pad in zip(trials, pads):
            if trial in rows:
                raise ValueError(f'Trial {trial} appears twice in the plan')
            rows[trial] = (group.get('material', ''), group.get('prefix', ''), pad,
                           group['condition'], group.get('note', ''))
    return rows


def build(raw, plan):
    metadata = [json.loads(p.read_text()) for p in sorted((raw / 'metadata').glob('*.json'))]
    metadata.sort(key=lambda m: m['trial_index'])
    trials = [m['trial_index'] for m in metadata]
    if trials != list(range(1, len(trials) + 1)):
        raise ValueError(f'Trial indices are not contiguous from 1: {trials}')
    times = [m['captured_at_utc'] for m in metadata]
    if any(a >= b for a, b in zip(times, times[1:])):
        raise ValueError('Capture timestamps do not increase with trial index')
    mapping = expand(plan)
    if set(mapping) != set(trials):
        raise ValueError(f'Plan covers {len(mapping)} trials but the export has {len(trials)}')
    seen, rows = {}, []
    for m in metadata:
        image = raw / m['image_path']
        digest = sha256(image)
        if digest != m['image_sha256']:
            raise ValueError(f'Image hash differs from phone metadata: {image}')
        material, prefix, pad, condition, note = mapping[m['trial_index']]
        negative = condition == 'negative'
        specimen = '' if negative else f'{prefix}-{pad}-A'
        repeat = 0 if negative else seen.get(specimen, 0) + 1
        if not negative:
            seen[specimen] = repeat
        app = m['actual_items'][0] if m['actual_items'] else {}
        rows.append({
            'trial': m['trial_index'], 'capture_id': m['capture_id'], 'image_file': m['image_path'],
            'image_sha256': digest, 'captured_at_utc': m['captured_at_utc'],
            'specimen_id': specimen or 'negative', 'material': material or 'none (non-target)',
            'pad_id': pad or '', 'condition': condition, 'expected_pads': 0 if negative else 1,
            'repeat_index': repeat, 'physical_specimen_count_contribution': int(repeat == 1),
            'app_recorded_specimen': app.get('specimen_id', ''), 'app_recorded_condition': app.get('condition', ''),
            'phone_tilt_deg': round(m.get('phone_tilt_from_horizontal_degrees') or 0, 3), 'note': note,
        })
    return rows, metadata


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('raw', type=Path, help='Unzipped phone export folder')
    parser.add_argument('--plan', type=Path, required=True)
    parser.add_argument('--source-zip-sha256', help='SHA-256 of the original phone ZIP, if available')
    parser.add_argument('--output', type=Path, required=True, help='Output stem; writes .csv and .json')
    args = parser.parse_args()
    plan = json.loads(args.plan.read_text())
    rows, metadata = build(args.raw, plan)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.with_suffix('.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)
    target = [r for r in rows if r['condition'] != 'negative']
    summary = {
        'session_id': metadata[0]['evaluation_session_id'],
        'session_name': metadata[0]['evaluation_session']['name'],
        'source_zip_sha256': args.source_zip_sha256,
        'raw_folder': str(args.raw),
        'camera_height_cm': plan.get('camera_height_cm'),
        'plan_note': plan.get('note', ''),
        'order_evidence': ('trial_index is contiguous 1..N and capture timestamps strictly increase with it; '
                           'every image SHA-256 matches its phone metadata. The app recorded a placeholder '
                           'specimen for every photo, so specimen identity comes from the owner-confirmed plan.'),
        'photos': len(rows), 'target_photos': len(target),
        'negative_photos': len(rows) - len(target),
        'physical_specimens': len({r['specimen_id'] for r in target}),
        'damaged_specimens': sorted({r['specimen_id'] for r in target if r['condition'] == 'damaged'}),
        'repeat_views': sum(r['repeat_index'] > 1 for r in target),
        'rows': rows,
    }
    args.output.with_suffix('.json').write_text(json.dumps(summary, indent=2) + '\n')
    print(json.dumps({k: v for k, v in summary.items() if k != 'rows'}, indent=2))


if __name__ == '__main__':
    main()
