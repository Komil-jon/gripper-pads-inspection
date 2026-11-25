"""Compare the PatchCore (stage 3) model of every pipeline version on surfaces no memory bank saw.

Each version's memory bank holds undamaged contact faces from the data that version was
trained with. Scoring uses the owner-reviewed contact masks, so stage 3 is measured on
its own (detector/U-Net errors excluded). Surfaces used:
  intact  - every visible contact face in test_real (batch 1) and test_real_v2 (batch 2);
            no memory bank used these test splits
  damaged - the three scratched Flexible 80A v2 pads (35 cm, trials 20-22), excluded from
            every memory bank
Each version uses its own stored threshold. Three damaged surfaces make the damaged
numbers a pilot observation; intact false alarms are the better-supported comparison.
"""
import argparse
import csv
import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from gripper_cv.anomaly import SurfaceDamageModel, auroc  # noqa: E402

VERSIONS = {'synthetic_baseline': 'weights/synthetic_baseline/damage.pt', 'reviewed_v2': 'weights/reviewed_v2/damage.pt',
            'v3': 'weights/v3/damage.pt', 'v4': 'weights/patchcore_v2/damage.pt'}
INTACT = [('real_v1_reviewed', 'test_real'), ('real_v2_reviewed', 'test_real_v2')]
DAMAGED = ['b35_t20_FLEX80-P01-A', 'b35_t21_FLEX80-P02-A', 'b35_t22_FLEX80-P03-A']


def material_of(root, image):
    materials = image.get('materials') or []
    if len(materials) == 1:
        return materials[0]
    meta = json.loads((root / 'metadata' / f"{Path(image['file_name']).stem}.json").read_text())
    return meta.get('material') or ('mixed' if len(materials) > 1 else 'unrecorded')


def surfaces(min_pixels=400):
    for dataset, split in INTACT:
        root = ROOT / 'data' / dataset
        coco = json.loads((root / 'annotations_coco.json').read_text())
        for image in coco['images']:
            if image['split'] != split:
                continue
            stem = Path(image['file_name']).stem
            contact = np.asarray(Image.open(root / 'contact_instances' / f'{stem}.png'))
            ids = [a['instance_id'] for a in coco['annotations'] if a['image_id'] == image['id'] and a['category_id'] == 2]
            for iid in ids:
                mask = contact == iid
                if mask.sum() >= min_pixels:
                    yield {'set': split, 'surface': f'{stem}#{iid}', 'condition': 'intact', 'material': material_of(root, image),
                           'image': root / image['file_name'], 'mask': mask}
    root = ROOT / 'data/real_v3_reviewed'
    for stem in DAMAGED:
        mask = np.asarray(Image.open(root / 'contact_instances' / f'{stem}.png')) > 0
        yield {'set': 'scratched', 'surface': stem, 'condition': 'damaged', 'material': 'Flexible 80A v2',
               'image': root / 'images' / f'{stem}.jpg', 'mask': mask}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--output', type=Path, default=ROOT / 'results/patchcore_comparison')
    parser.add_argument('--device', default='mps')
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    items = list(surfaces())
    images = {}
    rows, summary = [], []
    for version, path in VERSIONS.items():
        model = SurfaceDamageModel.load(ROOT / path, args.device)
        for item in items:
            image = images.setdefault(item['image'], Image.open(item['image']).convert('RGB'))
            result = model.score_surface(image, item['mask'])
            score = None if result is None else result['score']
            rows.append({'version': version, 'set': item['set'], 'surface': item['surface'], 'condition': item['condition'],
                         'material': item['material'], 'score': score, 'threshold': model.threshold,
                         'flagged': None if score is None else score >= model.threshold})
        mine = [r for r in rows if r['version'] == version and r['score'] is not None]
        intact = [r for r in mine if r['condition'] == 'intact']
        damaged = [r for r in mine if r['condition'] == 'damaged']
        by_material = {}
        for r in intact:
            entry = by_material.setdefault(r['material'], [0, 0])
            entry[0] += r['flagged']; entry[1] += 1
        summary.append({'version': version, 'threshold': model.threshold, 'memory_patches': int(model.memory.shape[0]),
                        'fit_crops': model.info.get('fit_crops'),
                        'intact_false_alarms': sum(r['flagged'] for r in intact), 'intact_surfaces': len(intact),
                        'damaged_flagged': sum(r['flagged'] for r in damaged), 'damaged_surfaces': len(damaged),
                        'intact_false_alarms_by_material': {k: f'{v[0]}/{v[1]}' for k, v in sorted(by_material.items())},
                        'damaged_scores': [round(r['score'], 3) for r in damaged],
                        'intact_score_median': float(np.median([r['score'] for r in intact])),
                        'intact_score_max': max(r['score'] for r in intact),
                        'auroc_damaged_vs_intact_exploratory': auroc([r['score'] for r in intact], [r['score'] for r in damaged])})
        print(json.dumps(summary[-1]), flush=True)
    with (args.output / 'surface_scores.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    (args.output / 'summary.json').write_text(json.dumps(summary, indent=1) + '\n')
    f = lambda v, d=3: '—' if v is None else f'{v:.{d}f}'
    lines = ['# Stage 3 (PatchCore) per pipeline version', '', __doc__.split('Each version uses')[0].strip(), '',
             '| Version | Memory bank (faces / patches) | Threshold | Intact false alarms | Scratched pads flagged | Scratched scores | Intact median / max | AUROC (exploratory) |',
             '| --- | --- | ---: | --- | --- | --- | --- | ---: |']
    for s in summary:
        lines.append(f"| {s['version']} | {s['fit_crops']} / {s['memory_patches']} | {f(s['threshold'])} | "
                     f"{s['intact_false_alarms']}/{s['intact_surfaces']} | {s['damaged_flagged']}/{s['damaged_surfaces']} | "
                     f"{', '.join(f(v, 2) for v in s['damaged_scores'])} | {f(s['intact_score_median'], 2)} / {f(s['intact_score_max'], 2)} | "
                     f"{f(s['auroc_damaged_vs_intact_exploratory'], 2)} |")
    lines += ['', 'Intact false alarms by material:', '']
    for s in summary:
        lines.append(f"- {s['version']}: " + ', '.join(f'{k} {v}' for k, v in s['intact_false_alarms_by_material'].items()))
    lines += ['', 'Three scratched pads of one material cannot establish damage sensitivity; '
              'the fresh station session with scratched pads of several materials is the real test.']
    (args.output / 'COMPARISON.md').write_text('\n'.join(lines) + '\n')


if __name__ == '__main__':
    main()
