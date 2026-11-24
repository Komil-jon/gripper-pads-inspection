"""Per-specimen comparison of a saved phone field-test baseline with a new analysis.

Reads the baseline phone ZIP's saved inspections (unchanged) and the new batch's
per-photo table from analyse_field_test.py, matching rows by specimen ID (first
view only, so repeat views are not double counted). Camera height, specimen
condition and session all differ between batches, so differences cannot be
attributed to one cause.
"""
import argparse
import csv
import io
import json
from pathlib import Path
import zipfile


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--baseline-zip', type=Path, required=True)
    parser.add_argument('--per-photo', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    baseline = {}
    with zipfile.ZipFile(args.baseline_zip) as z:
        for row in csv.DictReader(io.StringIO(z.read('manifest.csv').decode())):
            m = json.loads(z.read(row['metadata_path']))
            specimen = m['actual_items'][0]['specimen_id']
            record = json.loads(z.read(m['inspection_path'])) if m.get('inspection_status') == 'ok' else None
            objects = record['objects'] if record else []
            scores = [o['surface_damage'].get('score') for o in objects if o.get('surface_damage', {}).get('score') is not None]
            baseline[specimen] = {'baseline_trial': m['trial_index'], 'baseline_detections_768': len(objects),
                                  'baseline_patchcore_max': max(scores) if scores else None,
                                  'baseline_profile_conf': record['settings']['detector_confidence'] if record else None}
    new = {}
    for row in csv.DictReader(args.per_photo.open()):
        if row['condition'] == 'negative' or row['repeat_index'] != '1':
            continue
        entry = new.setdefault(row['specimen_id'], {'material': row['material'], 'condition_35cm': row['condition'],
                                                    'trial_35cm': row['trial']})
        entry[f'detections_35cm_{row["size"]}'] = int(row['detections'])
        entry[f'matched_35cm_{row["size"]}_draft'] = row.get('tp_draft_provisional') or row.get('tp_reviewed')
    rows = [{'specimen_id': s, **new[s], **baseline.get(s, {})} for s in new]
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open('w', newline='') as stream:
        fields = list(dict.fromkeys(k for r in rows for k in r))
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)
    both = [r for r in rows if 'baseline_detections_768' in r]
    print(json.dumps({'specimens_in_both': len(both),
                      'baseline_768_detected': sum(r['baseline_detections_768'] >= 1 for r in both),
                      'new_768_detected': sum(r.get('detections_35cm_768', 0) >= 1 for r in both),
                      'newly_detected': [r['specimen_id'] for r in both if r['baseline_detections_768'] == 0 and r.get('detections_35cm_768', 0) >= 1],
                      'lost': [r['specimen_id'] for r in both if r['baseline_detections_768'] >= 1 and r.get('detections_35cm_768', 0) == 0]}, indent=1))


if __name__ == '__main__':
    main()
