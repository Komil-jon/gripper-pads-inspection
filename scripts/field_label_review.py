"""Put a field-test batch and its draft labels into the label-editor dataset format.

The label editor (tools/label_editor/server.py) reviews a folder with
annotations_coco.json, metadata/, all_components/ and contact_instances/ ID-mask
PNGs. This builds that folder from the specimen manifest and a draft
reference_reviews.json: images are symlinks to the untouched originals and are
named trial_NN_<specimen>, the editor's "split" column shows the known condition,
and every object starts unreviewed. Draft contact faces are only the shrunk body
and must be redrawn.

Reviewed labels come back through the editor's Export dataset ZIP, which
analyse_field_test.py score --editor-export reads.
"""
import argparse
import json
import os
from pathlib import Path
import sys

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from gripper_station.field_review import polygon_mask  # noqa: E402


def stem_for(row):
    return f'trial_{row["trial"]:02d}_{row["specimen_id"]}'


def rle(mask):
    flat = mask.astype('uint8').ravel(order='F')
    edges = np.flatnonzero(np.diff(np.r_[0, flat, 0]))
    return {'size': list(mask.shape), 'counts': np.diff(np.r_[0, edges, len(flat)]).astype(int).tolist()}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--manifest', type=Path, required=True)
    parser.add_argument('--raw', type=Path, required=True)
    parser.add_argument('--drafts', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    manifest = json.loads(args.manifest.read_text())
    drafts = json.loads(args.drafts.read_text())['captures']
    out = args.output
    for name in ('images', 'metadata', 'all_components', 'contact_instances'):
        (out / name).mkdir(parents=True, exist_ok=True)
    images, annotations = [], []
    for row in manifest['rows']:
        stem = stem_for(row)
        link = out / 'images' / f'{stem}.jpg'
        if link.is_symlink() or link.exists():
            link.unlink()
        link.symlink_to(os.path.relpath((args.raw / row['image_file']).resolve(), link.parent.resolve()))
        with Image.open(link) as image:
            width, height = image.size
        draft = drafts[row['capture_id']]
        body_map = np.zeros((height, width), np.uint8)
        contact_map = body_map.copy()
        objects = []
        for iid, obj in enumerate(draft['objects'], 1):
            body = polygon_mask(obj['body_polygons'], [width, height], obj.get('body_holes'))
            contact = polygon_mask(obj['contact_polygons'], [width, height], obj.get('contact_holes')) & body
            body_map[body] = iid
            contact_map[contact] = iid
            objects.append({'instance_id': iid, 'kind': 'target_fingertip'})
            for category, mask in ((1, body), (2, contact)):
                ys, xs = np.nonzero(mask)
                if len(xs):
                    annotations.append({'id': len(annotations) + 1, 'image_id': row['trial'], 'instance_id': iid,
                                        'category_id': category, 'segmentation': rle(mask), 'iscrowd': 0,
                                        'bbox': [int(xs.min()), int(ys.min()), int(np.ptp(xs) + 1), int(np.ptp(ys) + 1)],
                                        'area': int(mask.sum()), 'annotation_method': 'draft_classical_threshold',
                                        'independently_human_verified': False})
        Image.fromarray(body_map).save(out / 'all_components' / f'{stem}.png')
        Image.fromarray(contact_map).save(out / 'contact_instances' / f'{stem}.png')
        negative = row['condition'] == 'negative'
        warning = (f'Trial {row["trial"]}: NO PAD expected ({row["note"] or "non-target object"}). Delete any object; approve the empty image.'
                   if negative else
                   f'Trial {row["trial"]} {row["specimen_id"]} ({row["material"]}, {row["condition"]}). DRAFT: check the body; '
                   'the contact face is only the shrunk body - redraw it on the visible contact face only.')
        (out / 'metadata' / f'{stem}.json').write_text(json.dumps({
            'scene_id': stem, 'trial': row['trial'], 'capture_id': row['capture_id'], 'specimen_id': row['specimen_id'],
            'material': row['material'], 'condition': row['condition'], 'objects': objects, 'review_reason': warning,
            'image_sha256': row['image_sha256']}, indent=1) + '\n')
        images.append({'id': row['trial'], 'file_name': f'images/{stem}.jpg', 'width': width, 'height': height,
                       'split': row['condition'], 'capture_id': row['capture_id'], 'image_sha256': row['image_sha256']})
    coco = {'info': {'description': f'Field test {manifest["session_name"]} at {manifest["camera_height_cm"]} cm - label review',
                     'label_quality': 'Unreviewed drafts (classical thresholding, no trained model). "split" holds the known condition.',
                     'source_zip_sha256': manifest['source_zip_sha256']},
            'images': images, 'annotations': annotations,
            'categories': [{'id': 1, 'name': 'pad_body'}, {'id': 2, 'name': 'contact_surface'}]}
    (out / 'annotations_coco.json').write_text(json.dumps(coco) + '\n')
    print(f'{len(images)} images, {len(annotations)} draft masks -> {out}')


if __name__ == '__main__':
    main()
