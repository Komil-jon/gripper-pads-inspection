"""Score the 37 conveyor faces of the 35 cm session with the all-batches PatchCore model.

Model: weights/patchcore_all_batches/damage.pt, built from the training and validation
photos of batches 1-3 with every 35 cm session photo (b35_*) left out, so none of the
test photos is in the memory bank. The 43 cm photos of the same physical pads are in it.
Limits come from the 20 % of training images held out of the memory bank:
  damaged = highest held-out undamaged score, check = 75th percentile of those scores.
Writes results/patchcore_comparison/scores_35cm_all_batches.json and prints the bands.
"""
import json
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
sys.path.insert(0, str(ROOT / 'scripts'))
from PIL import Image  # noqa: E402
from gripper_cv.anomaly import SurfaceDamageModel  # noqa: E402
from score_35cm_all_versions import surfaces  # noqa: E402

MODEL = ROOT / 'weights/patchcore_all_batches/damage.pt'


def band(score, check, damaged):
    return 'damaged' if score >= damaged else 'check' if score >= check else 'pass'


def main():
    model = SurfaceDamageModel.load(MODEL, 'mps')
    held = np.array(model.info['heldout_good_scores'], float)
    damaged, check = float(held.max()), float(np.percentile(held, 75))
    in_bank = set(model.info.get('heldout_images') or [])
    rows, images = [], {}
    for item in surfaces():
        image = images.setdefault(item['image'], Image.open(item['image']).convert('RGB'))
        score = model.score_surface(image, item['mask'])['score']
        assert item['dataset_key'] not in in_bank
        rows.append({'trial': item['trial'], 'specimen': item['specimen'], 'material': item['material'],
                     'condition': item['condition'], 'score': score, 'band': band(score, check, damaged)})
    out = {'model': str(MODEL.relative_to(ROOT)), 'memory_patches': int(model.memory.shape[0]),
           'fit_crops': model.info.get('fit_crops'), 'heldout_faces': len(held),
           'damaged_limit': damaged, 'check_limit': check,
           'rule': 'damaged = max held-out undamaged score; check = 75th percentile of held-out undamaged scores',
           'surfaces': rows}
    path = ROOT / 'results/patchcore_comparison/scores_35cm_all_batches.json'
    path.write_text(json.dumps(out, indent=1) + '\n')
    print(f'held-out faces {len(held)}, damaged >= {damaged:.3f}, check >= {check:.3f}')
    for cond in ('damaged', 'intact'):
        sel = [r for r in rows if r['condition'] == cond]
        counts = {b: sum(r['band'] == b for r in sel) for b in ('pass', 'check', 'damaged')}
        print(cond, len(sel), counts, sorted(round(r['score'], 3) for r in sel) if cond == 'damaged' else '')
    for b in ('check', 'damaged'):
        print(b, 'undamaged by material:', sorted(r['material'] for r in rows if r['condition'] == 'intact' and r['band'] == b))
    print(path)


if __name__ == '__main__':
    main()
