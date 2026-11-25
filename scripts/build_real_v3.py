"""Build real_v3: the two 24 November conveyor field batches as one label-editor dataset.

Same format as real_v2_reviewed (1536 x 2048 upright JPEGs, ID-mask PNGs, COCO RLE,
per-image metadata), so the label editor can review it and its export can be trained on.

Draft labels per photo (owner reviews every one):
  * model and classical drafts agree (body IoU >= 0.5): model body + contact
  * classical draft only: classical body, contact = shrunk body (redraw)
  * model only (classical failed): model body + contact
  * non-target photo: no objects
The model drafts come from the existing v3 pipeline at detector input 1280 (saved
inspection JSON); classical drafts from draft_field_references.py (no trained model).

Splits are left "unassigned"; assign them with an agreed, specimen-grouped rule before
training (see docs/real-v3-dataset.md).
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys

import cv2
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from gripper_station.field_review import decode_mask, polygon_mask  # noqa: E402

SIZE = (1536, 2048)
BATCHES = [
    {'tag': 'b43', 'name': '2026-11-24_43cm', 'height_cm': 43},
    {'tag': 'b35', 'name': '2026-11-24_35cm', 'height_cm': 35},
]


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def rle(mask):
    flat = mask.astype('uint8').ravel(order='F')
    edges = np.flatnonzero(np.diff(np.r_[0, flat, 0]))
    return {'size': list(mask.shape), 'counts': np.diff(np.r_[0, edges, len(flat)]).astype(int).tolist()}


def iou(a, b):
    union = np.logical_or(a, b).sum()
    return float(np.logical_and(a, b).sum() / union) if union else 0.0


def shrink(body):
    ys, xs = np.nonzero(body)
    if not len(xs):
        return body
    r = max(3, int(0.04 * min(np.ptp(xs), np.ptp(ys))))
    return cv2.erode(body.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1,) * 2)) > 0


def elongation(mask):
    """Length / width of the minimum-area rectangle; pads are about 1.5-2.5."""
    points = cv2.findNonZero(mask.astype(np.uint8))
    (_, _), (w, h), _ = cv2.minAreaRect(points)
    return max(w, h) / max(1.0, min(w, h))


def drafts_for(row, classical, inspection, size):
    """Return (list of (body, contact) full-res masks, source description)."""
    if row['condition'] == 'negative':
        return [], 'non-target photo: no pad (check for missed pads, then approve empty)'
    cls = None
    if classical and classical.get('objects'):
        o = classical['objects'][0]
        cls = polygon_mask(o['body_polygons'], size, o.get('body_holes'))
    model = []
    for obj in (inspection or {}).get('objects', []):
        body = decode_mask(obj['body']['mask_rle'], size)
        contact = decode_mask(obj['contact_surface']['mask_rle'], size) & body
        model.append((obj['detection_score'], body, contact))
    if cls is not None and cls.any():
        scored = sorted(((iou(cls, b), s, b, c) for s, b, c in model), key=lambda t: -t[0])
        if scored and scored[0][0] >= 0.5:
            overlap, score, body, contact = scored[0]
            return [(body, contact)], f'model draft (agrees with classical, IoU {overlap:.2f}): check body and contact'
        confident = [m for m in model if m[0] >= 0.75]
        if len(confident) == 1 and iou(cls, confident[0][1]) < 0.1 and (
                confident[0][1].sum() >= 0.5 * cls.sum() or elongation(cls) > 3.5):
            _, body, contact = confident[0]
            return [(body, contact)], 'model draft (classical draft disagreed): check carefully'
        return [(cls, shrink(cls))], 'classical body draft; contact is only the shrunk body: REDRAW the contact face'
    if model:
        _, body, contact = max(model, key=lambda m: m[0])
        return [(body, contact)], 'model draft only (classical failed): check carefully'
    return [], 'NO DRAFT: draw the pad body and contact face yourself'


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--output', type=Path, default=ROOT / 'data/real_v3')
    parser.add_argument('--model-size', type=int, default=1280)
    args = parser.parse_args()
    out = args.output
    if (out / 'annotations_coco.json').exists():
        sys.exit(f'{out} already exists; refusing to overwrite (it may hold the starting point of a review)')
    for name in ('images', 'metadata', 'all_components', 'target_instances', 'contact_instances'):
        (out / name).mkdir(parents=True, exist_ok=True)
    images, annotations, sources, counts = [], [], [], {}
    for batch in BATCHES:
        manifest = json.loads((ROOT / f'data/field_tests/{batch["name"]}_manifest.json').read_text())
        raw = ROOT / f'data/field_tests/{batch["name"]}_raw'
        classical = json.loads((ROOT / f'results/field_test_{batch["name"]}/labels/reference_reviews_DRAFT.json').read_text())['captures']
        inspections = ROOT / f'results/field_test_{batch["name"]}/runs/size_{args.model_size}/inspections'
        for row in manifest['rows']:
            stem = f'{batch["tag"]}_t{row["trial"]:02d}_{row["specimen_id"]}'
            original = raw / row['image_file']
            if sha256(original) != row['image_sha256']:
                raise ValueError(f'Original changed: {original}')
            with Image.open(original) as im:
                full = im.convert('RGB')
            size = list(full.size)
            inspection = json.loads((inspections / f'trial_{row["trial"]:02d}.json').read_text())
            objects, source = drafts_for(row, classical.get(row['capture_id']), inspection, size)
            counts[source.split(':')[0].split(' (')[0]] = counts.get(source.split(':')[0].split(' (')[0], 0) + 1
            small = full.resize(SIZE, Image.LANCZOS)
            small.save(out / 'images' / f'{stem}.jpg', quality=95)
            body_map = np.zeros((SIZE[1], SIZE[0]), np.uint8)
            contact_map = body_map.copy()
            meta_objects = []
            for iid, (body, contact) in enumerate(objects, 1):
                b = cv2.resize(body.astype(np.uint8), SIZE, interpolation=cv2.INTER_NEAREST) > 0
                c = cv2.resize(contact.astype(np.uint8), SIZE, interpolation=cv2.INTER_NEAREST) > 0
                c &= b
                body_map[b & (body_map == 0)] = iid
                contact_map[c & (body_map == iid)] = iid
                meta_objects.append({'instance_id': iid, 'kind': 'target_fingertip'})
                for category, mask in ((1, body_map == iid), (2, contact_map == iid)):
                    ys, xs = np.nonzero(mask)
                    if len(xs):
                        annotations.append({'id': len(annotations) + 1, 'image_id': 30000 + len(images) + 1,
                                            'instance_id': iid, 'category_id': category, 'segmentation': rle(mask),
                                            'bbox': [int(xs.min()), int(ys.min()), int(np.ptp(xs) + 1), int(np.ptp(ys) + 1)],
                                            'area': int(mask.sum()), 'iscrowd': 0, 'annotation_method': 'draft',
                                            'independently_human_verified': False})
            for folder, array in (('all_components', body_map), ('target_instances', body_map), ('contact_instances', contact_map)):
                Image.fromarray(array).save(out / folder / f'{stem}.png')
            warning = (f'{batch["tag"]} trial {row["trial"]} · {row["specimen_id"]} · {row["material"]} · {row["condition"]} · '
                       f'camera {batch["height_cm"]} cm. Draft: {source}.')
            meta = {'scene_id': stem, 'objects': meta_objects, 'review_reason': warning,
                    'batch': batch['name'], 'camera_height_cm': batch['height_cm'], 'trial': row['trial'],
                    'capture_id': row['capture_id'], 'specimen_id': row['specimen_id'], 'material': row['material'],
                    'pad_id': row['pad_id'], 'condition': row['condition'], 'repeat_index': row['repeat_index'],
                    'draft_source': source, 'original_sha256': row['image_sha256'], 'original_size': size}
            (out / 'metadata' / f'{stem}.json').write_text(json.dumps(meta, indent=1) + '\n')
            images.append({'id': 30000 + len(images) + 1, 'file_name': f'images/{stem}.jpg', 'width': SIZE[0], 'height': SIZE[1],
                           'split': 'unassigned', 'domain': 'real', 'capture_session': batch['name'], 'background': 'conveyor',
                           'materials': [] if row['condition'] == 'negative' else [row['material']],
                           'specimen_id': row['specimen_id'], 'condition': row['condition'], 'camera_height_cm': batch['height_cm'],
                           'original': {'capture_id': row['capture_id'], 'original_sha256': row['image_sha256'],
                                        'original_size': size, 'prepared_sha256': sha256(out / 'images' / f'{stem}.jpg')},
                           'annotation_status': 'unreviewed', 'human_reviewed': False})
            sources.append({'stem': stem, 'draft_source': source})
    coco = {'info': {'description': 'real_v3: conveyor field batches of 24 November 2026 (43 cm and 35 cm)',
                     'label_quality': 'Unreviewed drafts; owner review in the label editor required before use.',
                     'source_zip_sha256': {'2026-11-24_43cm': 'c2ef1d01af94761f05b55a1ffc9da44b5293e81a884ea6c903fb5940a4aa6c09',
                                           '2026-11-24_35cm': '1ac5f77b14d6908b08a2f1b6e55601624410513ff6798ab993f1d9ae3e5af492'}},
            'images': images, 'annotations': annotations,
            'categories': [{'id': 1, 'name': 'target_fingertip'}, {'id': 2, 'name': 'contact_surface'}]}
    (out / 'annotations_coco.json').write_text(json.dumps(coco) + '\n')
    (out / 'source_manifest.json').write_text(json.dumps({'images': sources, 'model_draft_input_size': args.model_size,
                                                          'draft_counts': counts}, indent=1) + '\n')
    print(f'{len(images)} images, {len(annotations)} draft masks -> {out}')
    print(json.dumps(counts, indent=1))


if __name__ == '__main__':
    main()
