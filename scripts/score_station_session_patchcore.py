"""Score the 22 reviewed contact faces of the 26 November station session with PatchCore models.

Test set: data/field_tests/2026-11-26_cv_reviewed (26 photos, none in any training batch; the
physical pads are the same prints as batch 3). Masks are the reviewed contact-face labels, so
only the memory bank differs between models. Three Flexible 80A pads (A01-A03) are scratched.
Limits per model come from its own held-out undamaged faces:
  damaged = highest held-out score, check = 75th percentile of held-out scores.

Usage: score_station_session_patchcore.py NAME=weights/.../damage.pt [NAME=...]
Writes results/patchcore_comparison/scores_station_2026-11-26_<NAME>.json.
"""
import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from gripper_cv.anomaly import SurfaceDamageModel  # noqa: E402

DATA = ROOT / 'data/field_tests/2026-11-26_cv_reviewed'
MATERIAL = {'P': 'PLA', 'G': 'Grey resin', 'A': 'Flexible 80A', 'B': 'Flexible 50A'}


def faces():
    coco = json.loads((DATA / 'annotations_coco.json').read_text())
    images = {im['id']: im for im in coco['images']}
    by_image = {}
    for a in coco['annotations']:
        if a['category_id'] == 2:
            by_image.setdefault(a['image_id'], []).append(a['instance_id'])
    for image_id, instances in sorted(by_image.items()):
        im = images[image_id]
        stem = Path(im['file_name']).stem
        pads = stem.split('_', 2)[-1].split('-')               # photo_19_P01-G02 -> ['P01', 'G02']
        image = ImageOps.exif_transpose(Image.open(DATA / im['file_name'])).convert('RGB')
        contact = np.asarray(Image.open(DATA / 'contact_instances' / f'{stem}.png'))
        masks = [contact == iid for iid in sorted(instances)]
        if len(pads) == 2:                                     # two pads: the opaque one is brighter
            grey = np.asarray(image.convert('L'), float)
            means = [grey[m].mean() for m in masks]
            first_brighter = means[0] > means[1]
            # PLA brighter than grey resin; Flexible 80A brighter than translucent 50A
            bright = pads[0] if pads[0][0] in 'PA' else pads[1]
            dull = pads[1] if bright == pads[0] else pads[0]
            pads = [bright, dull] if first_brighter else [dull, bright]
        for pad, mask in zip(pads, masks):
            yield {'photo': stem, 'pad': pad, 'material': MATERIAL[pad[0]], 'condition': im['condition'],
                   'contact_pixels': int(mask.sum())}, image, mask


def main():
    items = list(faces())
    for arg in sys.argv[1:]:
        name, path = arg.split('=', 1)
        model = SurfaceDamageModel.load(ROOT / path, 'mps')
        held = np.array(model.info['heldout_good_scores'], float)
        damaged, check = float(held.max()), float(np.percentile(held, 75))
        rows = []
        for meta, image, mask in items:
            score = model.score_surface(image, mask)['score']
            b = 'damaged' if score >= damaged else 'check' if score >= check else 'pass'
            rows.append({**meta, 'score': score, 'band': b})
        out = {'model': path, 'datasets': model.info.get('dataset'), 'fit_images': model.info.get('fit_images'),
               'memory_patches': int(model.memory.shape[0]), 'heldout_faces': len(held),
               'damaged_limit': damaged, 'check_limit': check, 'surfaces': rows}
        dest = ROOT / f'results/patchcore_comparison/scores_station_2026-11-26_{name}.json'
        dest.write_text(json.dumps(out, indent=1) + '\n')
        print(f'{name}: held-out {len(held)}, damaged >= {damaged:.3f}, check >= {check:.3f}')
        for cond in ('damaged', 'intact'):
            sel = [r for r in rows if r['condition'] == cond]
            print('  ', cond, len(sel), {x: sum(r['band'] == x for r in sel) for x in ('pass', 'check', 'damaged')},
                  [(r['pad'], round(r['score'], 2)) for r in sel] if cond == 'damaged' else
                  [(r['pad'], r['band']) for r in sel if r['band'] != 'pass'])


if __name__ == '__main__':
    main()
