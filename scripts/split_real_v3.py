"""Freeze the specimen-grouped train/validation/test split of real_v3.

Rule (agreed 25 November 2026, before any training on real_v3):
  * unit = physical specimen: all its photos (both camera heights, repeats) share a split;
    non-target photos are grouped by object, with look-alike objects grouped together;
  * per material: 2 specimens to test, 1 to validation, the rest to training;
  * the 8 test specimens must all be different pad designs (P01-P10), so the test covers
    as many geometries as possible;
  * non-target object groups: 2 test, 1 validation, the rest training;
  * random choice under these constraints with the recorded seed.
Writes data/manifests/real_v3_split.json and data/real_v3_splits/*.txt (image stems).
The dataset folder itself is not modified (the label editor fingerprints it).
"""
import argparse
from collections import defaultdict
import json
from pathlib import Path
import random

ROOT = Path(__file__).resolve().parents[1]
# Non-target photos grouped by object; look-alike parts share a group (conservative).
NEGATIVE_GROUPS = {
    'perforated_part': ['b43_t19', 'b35_t19'],
    'small_white_block': ['b35_t41', 'b35_t48'],
    'white_bracket': ['b35_t42'],
    'small_grey_part': ['b35_t43'],
    'grey_bracket': ['b35_t44'],
    'grey_holed_plate': ['b35_t45'],
    'grey_bent_parts': ['b35_t46', 'b35_t47', 'b35_t50'],
    'white_plate': ['b35_t49'],
}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--dataset', type=Path, default=ROOT / 'data/real_v3')
    parser.add_argument('--seed', type=int, default=20261125)
    args = parser.parse_args()
    stems = sorted(p.stem for p in (args.dataset / 'metadata').glob('*.json'))
    meta = {s: json.loads((args.dataset / 'metadata' / f'{s}.json').read_text()) for s in stems}
    specimens = defaultdict(list)
    for s, m in meta.items():
        if m['condition'] != 'negative':
            specimens[(m['material'], m['specimen_id'], m['pad_id'])].append(s)
    by_material = defaultdict(list)
    for key in sorted(specimens):
        by_material[key[0]].append(key)
    rng = random.Random(args.seed)
    for attempt in range(1, 10001):
        test, val = [], []
        for material in sorted(by_material):
            chosen = rng.sample(by_material[material], 3)
            test += chosen[:2]
            val.append(chosen[2])
        if len({k[2] for k in test}) == len(test):
            break
    else:
        raise RuntimeError('No split satisfies the distinct-design rule')
    groups = sorted(NEGATIVE_GROUPS)
    neg = rng.sample(groups, 3)
    neg_test, neg_val = neg[:2], neg[2:]
    split, records = {}, []
    for key, photos in specimens.items():
        name = 'test_real_v3' if key in test else 'val_real_v3' if key in val else 'train_real'
        for s in photos:
            split[s] = name
        records.append({'group': key[1], 'material': key[0], 'design': key[2], 'photos': len(photos), 'split': name,
                        'damaged_photos': sum(meta[s]['condition'] == 'damaged' for s in photos)})
    for group, prefixes in NEGATIVE_GROUPS.items():
        name = 'test_real_v3' if group in neg_test else 'val_real_v3' if group in neg_val else 'train_real'
        photos = [s for s in stems if any(s.startswith(p + '_') for p in prefixes)]
        if len(photos) != len(prefixes):
            raise ValueError(f'Group {group} matched {photos}')
        for s in photos:
            split[s] = name
        records.append({'group': group, 'material': 'none (non-target)', 'design': '', 'photos': len(photos), 'split': name,
                        'damaged_photos': 0})
    if set(split) != set(stems):
        raise ValueError('Some images were not assigned')
    out = ROOT / 'data/real_v3_splits'
    out.mkdir(parents=True, exist_ok=True)
    counts = {}
    for name in ('train_real', 'val_real_v3', 'test_real_v3'):
        chosen = sorted(s for s in stems if split[s] == name)
        (out / f'{name}.txt').write_text(''.join(f'images/{s}.jpg\n' for s in chosen))
        counts[name] = {'images': len(chosen),
                        'pad_photos': sum(meta[s]['condition'] != 'negative' for s in chosen),
                        'non_target_photos': sum(meta[s]['condition'] == 'negative' for s in chosen),
                        'specimens': len({meta[s]['specimen_id'] for s in chosen if meta[s]['condition'] != 'negative'})}
    summary = {'rule': __doc__.split('Writes')[0].strip(), 'seed': args.seed, 'attempts': attempt,
               'counts': counts, 'groups': sorted(records, key=lambda r: (r['split'], r['material'], r['group'])),
               'image_split': split}
    (ROOT / 'data/manifests/real_v3_split.json').write_text(json.dumps(summary, indent=1) + '\n')
    print(json.dumps(counts, indent=1))
    for r in summary['groups']:
        if r['split'] != 'train_real':
            print(r['split'], r['material'], r['group'], r['design'], r['photos'], 'damaged' if r['damaged_photos'] else '')


if __name__ == '__main__':
    main()
