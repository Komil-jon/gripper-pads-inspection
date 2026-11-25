"""Score the 35 cm station surfaces with every version's PatchCore (stage 3 only).

Surfaces: the 37 trusted on-pad contact faces of the 35 cm session (input 768, v3 pipeline
masks, undersized faces dropped), the same ones as the original report figure. Every
version scores the same masks, so only the memory bank differs. Records whether a surface
was in that version's memory bank (in-sample) and the threshold each version uses.
"""
import csv
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from PIL import Image  # noqa: E402
from gripper_cv.anomaly import SurfaceDamageModel  # noqa: E402
from gripper_station.field_review import decode_mask  # noqa: E402

VERSIONS = {'synthetic_baseline': 'weights/synthetic_baseline', 'reviewed_v2': 'weights/reviewed_v2',
            'v3': 'weights/v3', 'v4': 'weights/v4'}
RESULTS = ROOT / 'results/field_test_2026-11-24_35cm'


def surfaces():
    rows = [r for r in csv.DictReader((RESULTS / 'tables/surfaces_patchcore.csv').open())
            if r['size'] == '768' and r['on_pad_draft_provisional'] == 'True' and r['undersized_surface'] == 'False' and r['patchcore_score']]
    manifest = {r['trial']: r for r in json.loads((ROOT / 'data/field_tests/2026-11-24_35cm_manifest.json').read_text())['rows']}
    for r in rows:
        t = int(r['trial'])
        m = manifest[t]
        ins = json.loads((RESULTS / f'runs/size_768/inspections/trial_{t:02d}.json').read_text())
        obj = ins['objects'][int(r['object']) - 1]
        mask = decode_mask(obj['contact_surface']['mask_rle'], [ins['image']['width_px'], ins['image']['height_px']])
        yield {'trial': t, 'specimen': m['specimen_id'], 'material': r['material'], 'condition': r['condition'],
               'image': ROOT / 'data/field_tests/2026-11-24_35cm_raw' / m['image_file'], 'mask': mask,
               'dataset_key': f"dataset:images/b35_t{t:02d}_{m['specimen_id']}.jpg"}


def main():
    items = list(surfaces())
    images = {}
    out = {'versions': {}, 'surfaces': [{k: v for k, v in i.items() if k not in ('image', 'mask', 'dataset_key')} for i in items]}
    for name, folder in VERSIONS.items():
        manifest_path = ROOT / folder / 'installed_models.json'
        manifest = json.loads(manifest_path.read_text()) if manifest_path.is_file() else {}
        source = (manifest.get('damage') or {}).get('source')
        model = SurfaceDamageModel.load(ROOT / (source or f'{folder}/damage.pt'), 'mps')
        operating = manifest.get('damage_operating_threshold')
        held = set(model.info.get('heldout_images') or [])
        has_batch3 = any('real_v3' in d for d in model.info.get('dataset') or [])  # every batch 3 photo is train or val
        for item, row in zip(items, out['surfaces']):
            image = images.setdefault(item['image'], Image.open(item['image']).convert('RGB'))
            row[name] = model.score_surface(image, item['mask'])['score']
            in_bank = has_batch3 and item['condition'] != 'damaged' and item['dataset_key'] not in held
            row[f'{name}_in_bank'] = bool(in_bank)
        out['versions'][name] = {'stored_threshold': model.threshold, 'memory_patches': int(model.memory.shape[0]),
                                 'fit_crops': model.info.get('fit_crops'),
                                 'operating_threshold': operating['value'] if operating else model.threshold,
                                 'operating_rule': operating['rule'] if operating else 'stored: max held-out undamaged score'}
        print(name, out['versions'][name], 'in bank:', sum(r[f'{name}_in_bank'] for r in out['surfaces']), flush=True)
    path = ROOT / 'results/patchcore_comparison/scores_35cm_all_versions.json'
    path.write_text(json.dumps(out, indent=1) + '\n')
    print(path)


if __name__ == '__main__':
    main()
