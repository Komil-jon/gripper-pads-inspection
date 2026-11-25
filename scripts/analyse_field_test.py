"""Analyse an unzipped phone field test at several detector input sizes.

``run``   executes the existing three-stage InspectionPipeline (detector -> U-Net
          body/contact -> PatchCore) on every original photo, once per input size,
          with confidence and segmentation/PatchCore thresholds unchanged. It saves
          per-photo inspection JSON (exact RLE masks), overlays, timings and a
          separate detector-only candidate set for an exploratory confidence sweep.
``score`` turns saved predictions plus the specimen manifest and an optional
          reference_reviews.json (Studio Field-tests format) into tables. With
          ``--label-status draft`` every reference-based number is marked
          provisional; only ``reviewed`` labels with checked flags give final metrics.

Predictions are never used as reference labels. Failed detections stay in every table.
"""
import argparse
import csv
import hashlib
import json
import math
import platform
import statistics
import sys
import time
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from gripper_station.field_review import decode_mask, match, metric_counts, polygon_mask  # noqa: E402

SWEEP = [0.25, 0.30, 0.35, 0.40, 0.45, 0.50, 0.55, 0.60, 0.65, 0.70, 0.75, 0.80, 0.85, 0.90]
# Fixed before looking at any score: a surface is "undersized" (score not trusted)
# when the predicted contact covers <30% of the predicted body, PatchCore scored
# fewer than 16 feature cells, or (with references) the predicted body is <50% of
# the reference body area.
MIN_CONTACT_BODY_RATIO = 0.30
MIN_SCORED_CELLS = 16
MIN_BODY_REFERENCE_RATIO = 0.50
MATERIAL_ORDER = ['PLA', 'Grey resin', 'Flexible 80A v2', 'Flexible 50A']


def sha256(path):
    digest = hashlib.sha256()
    with open(path, 'rb') as stream:
        for block in iter(lambda: stream.read(1 << 20), b''):
            digest.update(block)
    return digest.hexdigest()


def write_csv(path, rows, fields=None):
    path.parent.mkdir(parents=True, exist_ok=True)
    fields = fields or (list(rows[0]) if rows else [])
    with path.open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, extrasaction='ignore')
        writer.writeheader()
        writer.writerows(rows)


def load_manifest(path):
    manifest = json.loads(Path(path).read_text())
    return manifest, {row['trial']: row for row in manifest['rows']}


# ---------------------------------------------------------------------------
# run
# ---------------------------------------------------------------------------
def run(args):
    import cv2
    import torch
    from PIL import Image
    from gripper_cv.pipeline import InspectionPipeline

    manifest, rows = load_manifest(args.manifest)
    raw = Path(args.raw)
    out = Path(args.output)
    environment = {'created_at': datetime.now(timezone.utc).isoformat(), 'python': platform.python_version(),
                   'torch': torch.__version__, 'platform': platform.platform(), 'machine': platform.machine()}
    try:
        import ultralytics
        environment['ultralytics'] = ultralytics.__version__
    except ImportError:
        pass
    for size in args.sizes:
        pipe = InspectionPipeline.from_args(model_dir=args.model_dir, conf=args.conf, device=args.device,
                                            threshold=args.seg_threshold, imgsz=size)
        device = pipe.device
        sync = (torch.mps.synchronize if device.type == 'mps' else
                torch.cuda.synchronize if device.type == 'cuda' else (lambda: None))
        print(pipe.describe(), flush=True)
        folder = out / 'runs' / f'size_{size}'
        (folder / 'inspections').mkdir(parents=True, exist_ok=True)
        (out / 'overlays' / f'size_{size}').mkdir(parents=True, exist_ok=True)
        # Warm-up on the first photo; its time is recorded separately, not in the statistics.
        first = Image.open(raw / rows[1]['image_file']).convert('RGB')
        sync(); t0 = time.perf_counter(); pipe.predict(first); sync(); warmup = time.perf_counter() - t0
        trials, candidates = [], {}
        for trial in sorted(rows):
            row = rows[trial]
            image = Image.open(raw / row['image_file']).convert('RGB')
            sync(); t0 = time.perf_counter()
            predictions = pipe.predict(image)
            sync(); elapsed = time.perf_counter() - t0
            record = pipe.record(image, predictions, {'trial': trial, 'capture_id': row['capture_id'],
                                                      'image_sha256': row['image_sha256']}, elapsed)
            (folder / 'inspections' / f'trial_{trial:02d}.json').write_text(json.dumps(record) + '\n')
            bgr = cv2.cvtColor(np.asarray(image), cv2.COLOR_RGB2BGR)
            shown = pipe.draw(bgr, predictions)
            label = f'trial {trial} | {row["specimen_id"]} | {row["condition"]} | input {size} conf {args.conf}'
            cv2.putText(shown, label, (40, 120), cv2.FONT_HERSHEY_SIMPLEX, 3, (0, 0, 0), 14)
            cv2.putText(shown, label, (40, 120), cv2.FONT_HERSHEY_SIMPLEX, 3, (255, 255, 255), 5)
            small = cv2.resize(shown, (900, 1200), interpolation=cv2.INTER_AREA)
            cv2.imwrite(str(out / 'overlays' / f'size_{size}' / f'trial_{trial:02d}.jpg'), small,
                        [cv2.IMWRITE_JPEG_QUALITY, 82])
            # Separate detector-only pass at a low floor for the exploratory sweep.
            sync(); t0 = time.perf_counter()
            result = pipe.inspector.detector.predict(source=image, device=str(device), conf=min(SWEEP),
                                                     imgsz=size, verbose=False, max_det=20)[0]
            sync(); detector_seconds = time.perf_counter() - t0
            candidates[trial] = [{'detection_bbox_xyxy_px': [float(v) for v in b], 'detection_score': float(s)}
                                 for b, s in zip(result.boxes.xyxy.cpu().numpy(), result.boxes.conf.cpu().numpy())]
            objects = []
            for obj in record['objects']:
                damage = obj.get('surface_damage', {})
                objects.append({'box': obj['detection_bbox_xyxy_px'], 'confidence': obj['detection_score'],
                                'body_area_px': obj['body']['area_px'], 'contact_area_px': obj['contact_surface']['area_px'],
                                'damage_status': damage.get('status'), 'damage_score': damage.get('score'),
                                'damage_normalised': damage.get('normalised_score'),
                                'scored_cells': damage.get('scored_patch_cells')})
            trials.append({'trial': trial, 'pipeline_seconds': elapsed, 'detector_only_seconds_floor_0_25': detector_seconds,
                           'objects': objects})
            print(f'size {size} trial {trial:02d}: {len(objects)} det, {elapsed*1000:.0f} ms', flush=True)
        c = pipe.choice
        summary = {'size': size, 'confidence': args.conf, 'segmentation_threshold': args.seg_threshold,
                   'damage_threshold': pipe.damage.threshold if pipe.damage else None,
                   'device': str(device), 'warmup_seconds_excluded': warmup, 'environment': environment,
                   'models': {'folder': str(c.folder.relative_to(ROOT)), 'run_id': c.run_id,
                              'detector': str(c.detector.relative_to(ROOT)), 'detector_sha256': sha256(c.detector),
                              'segmenter': str(c.segmenter.relative_to(ROOT)), 'segmenter_sha256': sha256(c.segmenter),
                              'damage': str(c.damage.relative_to(ROOT)) if c.damage else None,
                              'damage_sha256': sha256(c.damage) if c.damage else None},
                   'timing_note': ('pipeline_seconds = detector + U-Net + PatchCore for one photo already decoded in '
                                   'memory (JPEG decode and overlay drawing excluded), device synchronised before and '
                                   'after. The first photo was run once beforehand as warm-up.'),
                   'trials': trials}
        (folder / 'predictions.json').write_text(json.dumps(summary, indent=1) + '\n')
        (folder / 'detector_candidates_floor_0_25.json').write_text(json.dumps(
            {'size': size, 'floor': min(SWEEP), 'max_det': 20, 'detector_sha256': summary['models']['detector_sha256'],
             'captures': candidates}, indent=1) + '\n')


# ---------------------------------------------------------------------------
# score
# ---------------------------------------------------------------------------
def ref_mask(obj, kind, size_wh):
    """Reference mask from editor pixels (``<kind>_mask``) or Studio polygons."""
    if obj.get(kind + '_mask') is not None:
        return obj[kind + '_mask']
    return polygon_mask(obj.get(kind + '_polygons', []), size_wh, obj.get(kind + '_holes'))


def has_ref(obj, kind):
    mask = obj.get(kind + '_mask')
    return bool(obj.get(kind + '_polygons')) or (mask is not None and bool(mask.any()))


def editor_references(path, rows):
    """Read a label-editor 'Export dataset' ZIP or folder into per-trial references.

    Image approved -> boxes checked (counts for precision/recall); object ticked ->
    its body and contact masks checked (counts for IoU). Hardware objects are not pads.
    """
    import io
    import zipfile
    from PIL import Image
    path = Path(path)
    if path.suffix.lower() == '.zip':
        archive = zipfile.ZipFile(path)
        coco_name = next(n for n in archive.namelist() if n.endswith('annotations_coco.json'))
        prefix = coco_name[:-len('annotations_coco.json')]
        read = lambda name: archive.read(prefix + name)
    else:
        root = next(iter(path.glob('**/annotations_coco.json'))).parent
        read = lambda name: (root / name).read_bytes()
    coco = json.loads(read('annotations_coco.json'))
    by_capture = {row['capture_id']: trial for trial, row in rows.items()}
    refs = {}
    for image in coco['images']:
        stem = Path(image['file_name']).stem
        trial = by_capture.get(image.get('capture_id'), image['id'])
        meta = json.loads(read(f'metadata/{stem}.json'))
        body_map = np.array(Image.open(io.BytesIO(read(f'target_instances/{stem}.png'))))
        contact_map = np.array(Image.open(io.BytesIO(read(f'contact_instances/{stem}.png'))))
        objects = []
        for o in meta['objects']:
            if o['kind'] != 'target_fingertip':
                continue
            body = body_map == o['instance_id']
            ys, xs = np.nonzero(body)
            if not len(xs):
                continue
            objects.append({'bbox_xyxy': [int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1],
                            'body_mask': body, 'contact_mask': contact_map == o['instance_id'],
                            'body_reviewed': bool(o.get('reviewed')), 'contact_reviewed': bool(o.get('reviewed'))})
        refs[trial] = {'boxes_reviewed': meta.get('annotation_status') == 'approved', 'objects': objects}
    return refs


def references_by_trial(path, rows):
    if not path:
        return {}, None
    if Path(path).suffix.lower() == '.zip' or Path(path).is_dir():
        return editor_references(path, rows), None
    value = json.loads(Path(path).read_text())
    by_capture = {row['capture_id']: trial for trial, row in rows.items()}
    return {by_capture[c]: v for c, v in value.get('captures', {}).items() if c in by_capture}, value


def summarise_times(values):
    values = sorted(values)
    return {'n': len(values), 'mean_ms': 1000 * statistics.mean(values), 'median_ms': 1000 * statistics.median(values),
            'p90_ms': 1000 * values[min(len(values) - 1, math.ceil(0.9 * len(values)) - 1)],
            'min_ms': 1000 * values[0], 'max_ms': 1000 * values[-1]}


def auroc(good, bad):
    if not good or not bad:
        return None
    wins = sum((b > g) + 0.5 * (b == g) for b in bad for g in good)
    return wins / (len(good) * len(bad))


def score(args):
    manifest, rows = load_manifest(args.manifest)
    out = Path(args.output)
    refs, ref_file = references_by_trial(args.references, rows)
    status = args.label_status
    tag = 'reviewed' if status == 'reviewed' else 'draft_provisional'
    report = {'label_status': status, 'reference_file': str(args.references) if args.references else None,
              'reference_file_sha256': sha256(args.references) if args.references and Path(args.references).is_file() else None,
              'manifest': manifest | {'rows': None}, 'sizes': {}}
    per_trial_all, sweep_all, damage_all, material_all = [], [], [], []
    for size in args.sizes:
        folder = out / 'runs' / f'size_{size}'
        saved = json.loads((folder / 'predictions.json').read_text())
        candidates = json.loads((folder / 'detector_candidates_floor_0_25.json').read_text())['captures']
        size_rows = []
        tp = fp = fn = 0
        body_iou, contact_iou = [], []
        for t in saved['trials']:
            trial = t['trial']; row = rows[trial]; objects = t['objects']; negative = row['condition'] == 'negative'
            ref = refs.get(trial)
            # Reference objects counted only if checked (reviewed) or, for drafts, simply present.
            usable = ref is not None and (status == 'draft' or ref.get('boxes_reviewed'))
            out_row = {'size': size, 'trial': trial, 'specimen_id': row['specimen_id'], 'material': row['material'],
                       'condition': row['condition'], 'repeat_index': row['repeat_index'], 'expected_pads': row['expected_pads'],
                       'detections': len(objects), 'max_confidence': max((o['confidence'] for o in objects), default=None),
                       'pipeline_ms': 1000 * t['pipeline_seconds']}
            if usable:
                predictions = [{'detection_bbox_xyxy_px': o['box']} for o in objects]
                pairs, extra, missed = match(predictions, ref.get('objects', []))
                tp += len(pairs); fp += extra; fn += missed
                matched = {i: (j, ov) for i, j, ov in pairs}
                out_row.update({f'tp_{tag}': len(pairs), f'fp_{tag}': extra, f'fn_{tag}': missed,
                                f'box_iou_{tag}': max((ov for _, _, ov in pairs), default=None)})
                inspection = json.loads((folder / 'inspections' / f'trial_{trial:02d}.json').read_text())
                size_wh = [inspection['image']['width_px'], inspection['image']['height_px']]
                for kind, key, store in [('body', 'body', body_iou), ('contact', 'contact_surface', contact_iou)]:
                    ref_objects = ref.get('objects', [])
                    checked = all(o.get(kind + '_reviewed') for o in ref_objects) if status == 'reviewed' else True
                    has_geometry = bool(ref_objects) and all(has_ref(o, kind) for o in ref_objects)
                    # IoU only over photos with a labelled pad (as in Studio); negatives count as box FPs instead.
                    if not checked or not has_geometry:
                        continue
                    truth = np.zeros((size_wh[1], size_wh[0]), bool); pred = truth.copy()
                    for o in ref_objects:
                        truth |= ref_mask(o, kind, size_wh)
                    for o in inspection['objects']:
                        pred |= decode_mask(o[key]['mask_rle'], size_wh)
                    union = int((pred | truth).sum())
                    value = float((pred & truth).sum()) / union if union else 1.0
                    store.append(value)
                    out_row[f'{kind}_iou_{tag}'] = value
                ref_body_area = None
                if ref.get('objects') and has_ref(ref['objects'][0], 'body'):
                    ref_body_area = int(ref_mask(ref['objects'][0], 'body', size_wh).sum())
                out_row['reference_body_area_px'] = ref_body_area
            else:
                matched = {}
                out_row['reference_body_area_px'] = None
            # Count-based view (no reference): target photo detected if any box; extras beyond one are FPs.
            out_row['count_detected'] = int(not negative and len(objects) >= 1)
            out_row['count_fp'] = len(objects) if negative else max(0, len(objects) - 1)
            # Per-object mask / PatchCore details.
            for index, o in enumerate(objects):
                ratio = o['contact_area_px'] / o['body_area_px'] if o['body_area_px'] else 0.0
                reasons = []
                if ratio < MIN_CONTACT_BODY_RATIO:
                    reasons.append(f'contact/body {ratio:.2f} < {MIN_CONTACT_BODY_RATIO}')
                if o['scored_cells'] is not None and o['scored_cells'] < MIN_SCORED_CELLS:
                    reasons.append(f'scored cells {o["scored_cells"]} < {MIN_SCORED_CELLS}')
                if out_row['reference_body_area_px'] and o['body_area_px'] < MIN_BODY_REFERENCE_RATIO * out_row['reference_body_area_px']:
                    reasons.append(f'body {o["body_area_px"]} px < {MIN_BODY_REFERENCE_RATIO} x reference')
                on_pad = (index in matched) if usable else None
                damage_all.append({'size': size, 'trial': trial, 'object': index + 1, 'specimen_id': row['specimen_id'],
                                   'material': row['material'], 'condition': row['condition'], 'repeat_index': row['repeat_index'],
                                   'confidence': round(o['confidence'], 4), 'on_pad_' + tag: on_pad,
                                   'body_area_px': o['body_area_px'], 'contact_area_px': o['contact_area_px'],
                                   'contact_body_ratio': round(ratio, 3), 'scored_cells': o['scored_cells'],
                                   'patchcore_status': o['damage_status'], 'patchcore_score': o['damage_score'],
                                   'patchcore_normalised': o['damage_normalised'],
                                   'flagged': o['damage_status'] == 'flagged', 'undersized_surface': bool(reasons),
                                   'undersized_reasons': '; '.join(reasons)})
            size_rows.append(out_row)
        per_trial_all.extend(size_rows)

        # Per-material detection table (target photos), plus negatives.
        materials = []
        for material in MATERIAL_ORDER + ['ALL TARGET PHOTOS']:
            subset = [r for r in size_rows if r['condition'] != 'negative' and (material == 'ALL TARGET PHOTOS' or r['material'] == material)]
            entry = {'size': size, 'material': material, 'photos': len(subset),
                     'physical_specimens': len({r['specimen_id'] for r in subset}),
                     'count_detected': sum(r['count_detected'] for r in subset),
                     'count_missed': sum(1 - r['count_detected'] for r in subset),
                     'count_extra_boxes': sum(r['count_fp'] for r in subset)}
            if refs:
                entry.update({f'tp_{tag}': sum(r.get(f'tp_{tag}', 0) for r in subset),
                              f'fp_{tag}': sum(r.get(f'fp_{tag}', 0) for r in subset),
                              f'fn_{tag}': sum(r.get(f'fn_{tag}', 0) for r in subset),
                              'labelled_photos': sum(f'tp_{tag}' in r for r in subset)})
            materials.append(entry)
        negatives = [r for r in size_rows if r['condition'] == 'negative']
        materials.append({'size': size, 'material': 'NEGATIVES (no pad)', 'photos': len(negatives), 'physical_specimens': 0,
                          'count_detected': None, 'count_missed': None,
                          'count_extra_boxes': sum(r['detections'] for r in negatives),
                          'negative_photos_with_any_box': sum(r['detections'] > 0 for r in negatives)})
        material_all.extend(materials)

        # Confidence sweep (exploratory; detector-only candidates).
        for threshold in SWEEP:
            target = negatives_fp = images_any = boxes = 0
            draft = defaultdict(int)
            for trial, row in rows.items():
                kept = [c for c in candidates[str(trial)] if c['detection_score'] >= threshold]
                boxes += len(kept)
                if row['condition'] == 'negative':
                    negatives_fp += len(kept)
                else:
                    target += bool(kept); images_any += bool(kept)
                ref = refs.get(trial)
                if ref is not None and (status == 'draft' or ref.get('boxes_reviewed')):
                    pairs, extra, missed = match(kept, ref.get('objects', []))
                    draft['tp'] += len(pairs); draft['fp'] += extra; draft['fn'] += missed
            entry = {'size': size, 'confidence': threshold, 'boxes': boxes, 'target_photos_with_any_box': target,
                     'negative_photo_boxes': negatives_fp}
            if refs:
                metrics = metric_counts(draft['tp'], draft['fp'], draft['fn'])
                entry.update({f'{k}_{tag}': v for k, v in metrics.items()})
            sweep_all.append(entry)

        size_damage = [d for d in damage_all if d['size'] == size]
        scored = [d for d in size_damage if d['patchcore_score'] is not None and d['condition'] != 'negative']
        on_pad = [d for d in scored if d.get('on_pad_' + tag) in (True, None)]
        trusted = [d for d in on_pad if not d['undersized_surface']]
        intact = [d['patchcore_score'] for d in trusted if d['condition'] == 'intact']
        damaged = [d['patchcore_score'] for d in trusted if d['condition'] == 'damaged']
        report['sizes'][size] = {
            'models': saved['models'], 'device': saved['device'], 'confidence': saved['confidence'],
            'segmentation_threshold': saved['segmentation_threshold'], 'damage_threshold': saved['damage_threshold'],
            'timing_pipeline': summarise_times([t['pipeline_seconds'] for t in saved['trials']]),
            'timing_detector_only_floor_0_25': summarise_times([t['detector_only_seconds_floor_0_25'] for t in saved['trials']]),
            'warmup_seconds_excluded': saved['warmup_seconds_excluded'],
            'reference_metrics': ({**metric_counts(tp, fp, fn), 'label_status': status,
                                   'body_iou_mean': float(np.mean(body_iou)) if body_iou else None,
                                   'contact_iou_mean': float(np.mean(contact_iou)) if contact_iou else None,
                                   'body_iou_images': len(body_iou), 'contact_iou_images': len(contact_iou)} if refs else None),
            'patchcore': {
                'scored_surfaces_target_photos': len(scored),
                'scored_surfaces_on_negative_photos': sum(d['patchcore_score'] is not None for d in size_damage if d['condition'] == 'negative'),
                'flagged_on_negative_photos': sum(d['flagged'] for d in size_damage if d['condition'] == 'negative'),
                'undersized_surfaces': sum(d['undersized_surface'] for d in scored),
                'intact_scored_trusted': len(intact),
                'intact_flagged_trusted': sum(s >= saved['damage_threshold'] for s in intact),
                'damaged_scored_trusted': len(damaged),
                'damaged_flagged_trusted': sum(s >= saved['damage_threshold'] for s in damaged),
                'intact_score_range': [min(intact), max(intact)] if intact else None,
                'damaged_scores': sorted(damaged),
                'exploratory_auroc_damaged_vs_intact': auroc(intact, damaged),
                'separable_candidate_threshold_development_only': (
                    (max(intact) + min(damaged)) / 2 if intact and damaged and min(damaged) > max(intact) else None),
                'note': ('Trusted = scored, on a pad (per reference boxes when supplied) and not undersized. '
                         'Stored threshold unchanged. Any candidate threshold here is development/calibration only: '
                         'three damaged specimens cannot validate it.'),
            },
        }
    write_csv(out / 'tables' / 'per_photo.csv', per_trial_all, sorted({k for r in per_trial_all for k in r},
              key=lambda k: list(per_trial_all[0]).index(k) if k in per_trial_all[0] else 99))
    write_csv(out / 'tables' / 'detection_by_material.csv', material_all, sorted({k for r in material_all for k in r},
              key=lambda k: list(material_all[0]).index(k) if k in material_all[0] else 99))
    write_csv(out / 'tables' / 'surfaces_patchcore.csv', damage_all)
    write_csv(out / 'tables' / 'confidence_sweep_exploratory.csv', sweep_all)
    timing = [{'size': s, 'stage': stage, **v[key]} for s, v in report['sizes'].items()
              for stage, key in [('three-stage pipeline', 'timing_pipeline'), ('detector only (floor 0.25)', 'timing_detector_only_floor_0_25')]]
    write_csv(out / 'tables' / 'timing.csv', timing)
    (out / 'results.json').write_text(json.dumps(report, indent=2, default=str) + '\n')
    print(json.dumps({s: {k: v for k, v in r.items() if k in ('reference_metrics', 'patchcore', 'timing_pipeline')}
                      for s, r in report['sizes'].items()}, indent=1, default=str))


def read_csv(path):
    return list(csv.DictReader(Path(path).open())) if Path(path).is_file() else []


def f(value, digits=3):
    if value in (None, ''):
        return '—'
    try:
        value = float(value)
    except (TypeError, ValueError):
        return str(value)
    return f'{value:.{digits}f}'


def report(args):
    """Write SUMMARY.md from saved results; re-run after the owner's corrected labels."""
    out = Path(args.output)
    results = json.loads((out / 'results.json').read_text())
    manifest = results['manifest']
    status = results['label_status']
    tag = 'reviewed' if status == 'reviewed' else 'draft_provisional'
    sizes = [str(s) for s in results['sizes']]
    materials = read_csv(out / 'tables' / 'detection_by_material.csv')
    surfaces = read_csv(out / 'tables' / 'surfaces_patchcore.csv')
    sweep = read_csv(out / 'tables' / 'confidence_sweep_exploratory.csv')
    timing_rows = read_csv(out / 'tables' / 'timing_interleaved_summary.csv')
    banner = ('**Label status: REVIEWED.** Reference numbers below use only boxes/outlines the owner checked in Studio.'
              if status == 'reviewed' else
              '**Label status: DRAFT — PROVISIONAL.** Reference-matched numbers (TP/FP/FN, precision/recall, IoU, '
              '"on pad") use assistant draft boxes/outlines that the owner has not yet reviewed. Do not quote them as '
              'final results. Count-based columns do not depend on labels.')
    m0 = results['sizes'][sizes[0]]
    lines = [f'# Field test 24 November 2026 — phone at 35 cm', '', banner, '',
             '## Setup', '',
             f'- {manifest["photos"]} photos from one session: {manifest["target_photos"]} pad photos of '
             f'{manifest["physical_specimens"]} physical specimens ({manifest["repeat_views"]} repeat views of PLA P01–P03) '
             f'and {manifest["negative_photos"]} negatives (station parts/non-target objects, no pad).',
             f'- Damaged (scratched by the owner): {", ".join(manifest["damaged_specimens"])}. All others intact.',
             f'- Capture-plan notes: {manifest.get("plan_note", "")}',
             f'- Phone fixed above the conveyor at {manifest["camera_height_cm"]} cm (scanCONTROL 2700-100 working distance); '
             'batch 1 was about 43 cm. Native 3000 × 4000 JPEGs, phone torch on.',
             f'- Original ZIP SHA-256 `{manifest["source_zip_sha256"]}`; per-image hashes in '
             '`data/field_tests/2026-11-24_35cm_manifest.csv`. Specimen identity applied by capture order '
             '(contiguous trial index, strictly increasing timestamps), confirmed by the owner.',
             f'- Models (active `{m0["models"]["folder"]}`, run `{m0["models"]["run_id"]}`): detector `{m0["models"]["detector_sha256"]}`, '
             f'U-Net `{m0["models"]["segmenter_sha256"]}`, PatchCore `{m0["models"]["damage_sha256"]}`.',
             f'- Detector confidence {m0["confidence"]} (frozen batch-1 operating point), segmentation threshold '
             f'{m0["segmentation_threshold"]}, stored PatchCore threshold {f(m0["damage_threshold"], 4)} (unchanged). '
             f'Inputs {", ".join(sizes)} px on the same photos; device {m0["device"]}.', '',
             '## Report table — detection by material', '',
             'Detected / missed are pad photos; FP = extra boxes. ' +
             ('Matched at box IoU ≥ 0.5 to the reference box.' if status == 'reviewed' else
              'Matched at box IoU ≥ 0.5 to DRAFT boxes (provisional).'), '']
    header = '| Material | Photos (specimens) | ' + ' | '.join(f'{s}: det / miss / FP' for s in sizes) + ' |'
    lines += [header, '|' + ' --- |' * (2 + len(sizes))]
    names = [r['material'] for r in materials if r['size'] == sizes[0]]
    for name in names:
        cells = []
        for s in sizes:
            r = next(x for x in materials if x['size'] == s and x['material'] == name)
            if name.startswith('NEGATIVES'):
                cells.append(f'— / — / {r["count_extra_boxes"]} ({r["negative_photos_with_any_box"]} photos)')
            elif f'tp_{tag}' in r and r[f'tp_{tag}'] != '':
                cells.append(f'{r[f"tp_{tag}"]} / {r[f"fn_{tag}"]} / {r[f"fp_{tag}"]}')
            else:
                cells.append(f'{r["count_detected"]} / {r["count_missed"]} / {r["count_extra_boxes"]}')
        r0 = next(x for x in materials if x['size'] == sizes[0] and x['material'] == name)
        label = f'**{name}**' if name.startswith(('ALL', 'NEG')) else name
        lines.append(f'| {label} | {r0["photos"]} ({r0["physical_specimens"]}) | ' + ' | '.join(cells) + ' |')
    lines += ['', '| Input | TP | FP | FN | Precision | Recall | F1 | Body IoU (n) | Contact IoU (n) |', '| --- |' + ' --- |' * 8]
    for s in sizes:
        m = results['sizes'][s]['reference_metrics'] or {}
        lines.append(f'| {s} | {m.get("tp", "—")} | {m.get("fp", "—")} | {m.get("fn", "—")} | {f(m.get("precision"))} | '
                     f'{f(m.get("recall"))} | {f(m.get("f1"))} | {f(m.get("body_iou_mean"))} ({m.get("body_iou_images", 0)}) | '
                     f'{f(m.get("contact_iou_mean"))} ({m.get("contact_iou_images", 0)}) |')
    lines += ['', 'Precision/recall count every box on all 50 photos (negatives included). IoU is full-image union IoU per '
              'pad photo (extra predicted regions and missed labelled regions included), averaged over labelled pad photos. '
              + ('' if status == 'reviewed' else 'Draft contact outlines are only the body outline shrunk inwards, so the '
                 'draft contact IoU is not meaningful until contact faces are redrawn.'), '']
    fps = [x for x in surfaces if x.get('on_pad_' + tag) == 'False']
    per_photo = read_csv(out / 'tables' / 'per_photo.csv')
    lines += ['### Where the false positives are', '']
    if fps:
        lines.append('| Input | Photo | Specimen / negative | Confidence | Box x1, y1, x2, y2 (px) |')
        lines.append('| --- | --- | --- | --- | --- |')
        detail = {}
        for s in sizes:
            saved = json.loads((out / 'runs' / f'size_{s}' / 'predictions.json').read_text())
            detail[s] = {t['trial']: t['objects'] for t in saved['trials']}
        for x in fps:
            box = detail[x['size']][int(x['trial'])][int(x['object']) - 1]['box']
            lines.append(f'| {x["size"]} | {x["trial"]} | {x["specimen_id"]} | {x["confidence"]} | '
                         + ', '.join(str(round(v)) for v in box) + ' |')
        lines += ['', 'Check the overlays: in this run every unmatched box lay on fixed station hardware at the lower-left '
                  'belt frame or the left frame edge, not on the negative objects themselves. A fixed belt region of '
                  'interest is a candidate fix; it was identified after seeing these results, so it must be frozen and '
                  'tested on new photos before it can be reported as an improvement.', '']
    else:
        lines += ['No unmatched boxes.', '']
    # PatchCore
    lines += ['## PatchCore surface scores', '',
              f'Stored threshold {f(m0["damage_threshold"], 4)} (unchanged). A score is "trusted" only if the surface is on a '
              f'pad (reference-matched box) and its contact mask is not undersized (contact < {MIN_CONTACT_BODY_RATIO} × '
              f'body, < {MIN_SCORED_CELLS} scored cells, or body < {MIN_BODY_REFERENCE_RATIO} × reference body; rule fixed '
              'before looking at scores).', '',
              '| Input | Pad surfaces scored | Undersized (excluded) | Intact flagged / trusted | Damaged flagged / trusted | Intact score range | Exploratory AUROC (all materials) |',
              '| --- |' + ' --- |' * 6]
    for s in sizes:
        p = results['sizes'][s]['patchcore']
        on = [x for x in surfaces if x['size'] == s and x.get('on_pad_' + tag) in ('True', '') and x['patchcore_score']]
        lines.append(f'| {s} | {len(on)} | {sum(x["undersized_surface"] == "True" for x in on)} | {p["intact_flagged_trusted"]} / {p["intact_scored_trusted"]} | '
                     f'{p["damaged_flagged_trusted"]} / {p["damaged_scored_trusted"]} | '
                     f'{f(p["intact_score_range"][0]) if p["intact_score_range"] else "—"}–{f(p["intact_score_range"][1]) if p["intact_score_range"] else "—"} | '
                     f'{f(p["exploratory_auroc_damaged_vs_intact"], 2)} |')
    lines += ['', '### Damaged Flexible 80A v2 pads vs intact pads', '',
              '| Input | Specimen | Condition | Score | Flagged | Contact/body | Note |', '| --- | --- | --- | --- | --- | --- | --- |']
    for s in sizes:
        for x in surfaces:
            if x['size'] == s and x['material'] == 'Flexible 80A v2' and x.get('on_pad_' + tag) in ('True', ''):
                lines.append(f'| {s} | {x["specimen_id"]} | {x["condition"]} | {f(x["patchcore_score"])} | '
                             f'{"yes" if x["flagged"] == "True" else "no"} | {x["contact_body_ratio"]} | {x["undersized_reasons"]} |')
    lines += ['', '| Input | Material (intact, trusted) | n | Min | Median | Max | Flagged |', '| --- |' + ' --- |' * 6]
    for s in sizes:
        for mat in MATERIAL_ORDER:
            sc = [float(x['patchcore_score']) for x in surfaces if x['size'] == s and x['material'] == mat
                  and x['condition'] == 'intact' and x.get('on_pad_' + tag) in ('True', '') and x['patchcore_score']
                  and x['undersized_surface'] == 'False']
            if sc:
                lines.append(f'| {s} | {mat} | {len(sc)} | {f(min(sc))} | {f(statistics.median(sc))} | {f(max(sc))} | '
                             f'{sum(v >= m0["damage_threshold"] for v in sc)} |')
    flex = {}
    for s in sizes:
        good = [float(x['patchcore_score']) for x in surfaces if x['size'] == s and x['material'] == 'Flexible 80A v2'
                and x['condition'] == 'intact' and x.get('on_pad_' + tag) in ('True', '') and x['undersized_surface'] == 'False' and x['patchcore_score']]
        bad = [float(x['patchcore_score']) for x in surfaces if x['size'] == s and x['condition'] == 'damaged'
               and x.get('on_pad_' + tag) in ('True', '') and x['undersized_surface'] == 'False' and x['patchcore_score']]
        flex[s] = auroc(good, bad)
    undersized = [x for x in surfaces if x['undersized_surface'] == 'True' and x.get('on_pad_' + tag) in ('True', '')]
    lines += ['', 'Material-matched exploratory AUROC (3 damaged vs 5 intact Flexible 80A v2): '
              + ', '.join(f'{s}: {f(flex[s], 2)}' for s in sizes) + '.',
              'Undersized contact masks (score not trusted): '
              + ('; '.join(f'{x["size"]} trial {x["trial"]} {x["specimen_id"]} ({x["undersized_reasons"]}, score {f(x["patchcore_score"])})' for x in undersized) or 'none') + '.', '',
              'Interpretation: three damaged specimens make every damage number a pilot/calibration observation. '
              'Any threshold chosen from these scores is development data and needs a separate damaged/intact test set. '
              'PatchCore scores unusual appearance, not scratch depth or grip capacity.', '']
    # Timing
    lines += ['## Inference time per photo', '',
              'Interleaved run: all three input sizes loaded together, size order shuffled per photo, 3 repeats per '
              'photo, median per photo; photo already decoded in memory; device synchronised; warm-up excluded.', '',
              '| Input | All 50 photos: median / mean / p90 (ms) | Photos with one pad: median / p90 (ms) |', '| --- | --- | --- |']
    for r in timing_rows:
        lines.append(f'| {r["size"]} | {r["all_median_ms"]} / {r["all_mean_ms"]} / {r["all_p90_ms"]} | '
                     f'{r["one_pad_median_ms"]} / {r["one_pad_p90_ms"]} (n={r["one_pad_images"]}) |')
    lines += ['', 'The first sequential analysis run (one size after another) also recorded times '
              '(`tables/timing.csv`); its order effects made 1280 look faster than 768, so it is not used for comparison.', '']
    # Batch 1
    comparison = read_csv(out / 'tables' / 'batch1_vs_35cm_by_specimen.csv')
    if comparison:
        base = sum(int(r['baseline_detections_768']) >= 1 for r in comparison if r.get('baseline_detections_768'))
        lines += ['## Comparison with batch 1 (about 43 cm)', '',
                  f'Same {len(comparison)} target specimens in the same order (batch 1 had 37 photos; its photo 19 is the '
                  'same out-of-catalogue part, so it is excluded here as well). Batch 1 saved phone results at input 768, '
                  f'confidence 0.75: {base}/{len(comparison)} of these specimens had a detection (reproduced from the batch-1 '
                  'ZIP). Batch 1 also reported 34/37 draft-reference matches at input 1280 (detector-only diagnostic, '
                  'unreviewed labels, including that part).', '',
                  '| Input | Batch 1 (43 cm) specimens detected | This batch (35 cm), first views detected |', '| --- | --- | --- |']
        for s in sizes:
            new = sum(int(r.get(f'detections_35cm_{s}') or 0) >= 1 for r in comparison)
            lines.append(f'| {s} | {base if s == "768" else ("34/37 draft matches (incl. photo-19 part)" if s == "1280" else "not run")} | {new} / {len(comparison)} |')
        lines += ['', 'Camera height, scene framing, session and the condition of three specimens all changed between '
                  'batches, so the improvement cannot be attributed to camera height alone. The controlled comparison '
                  'is between input sizes on the same new photos.', '']
    # Sweep
    lines += ['## Exploratory confidence sweep (detector only)', '',
              'Candidates generated once at confidence 0.25 per input size and filtered. Exploratory: choosing an '
              'operating point from this batch would make it development data.', '',
              '| Confidence | ' + ' | '.join(f'{s}: target photos with box / negative boxes / TP-FP-FN' for s in sizes) + ' |',
              '|' + ' --- |' * (1 + len(sizes))]
    for c in sorted({r['confidence'] for r in sweep}, key=float):
        cells = []
        for s in sizes:
            r = next(x for x in sweep if x['size'] == s and x['confidence'] == c)
            cells.append(f'{r["target_photos_with_any_box"]} / {r["negative_photo_boxes"]} / '
                         f'{r.get("tp_" + tag, "—")}-{r.get("fp_" + tag, "—")}-{r.get("fn_" + tag, "—")}')
        lines.append(f'| {c} | ' + ' | '.join(cells) + ' |')
    lines += ['', '## Limitations', '',
              f'- One session, one camera position and lighting; {manifest["physical_specimens"]} physical specimens '
              f'({manifest["target_photos"]} pad photos); {manifest["negative_photos"]} non-target photos.',
              '- Three damaged specimens, all Flexible 80A v2; damage sensitivity is not established.',
              '- ' + ('Reference labels reviewed by the owner.' if status == 'reviewed' else
                      'Reference labels are unreviewed drafts; reference-based numbers are provisional.'),
              '- Specimens and settings overlap with earlier development work; this is not an untouched held-out test.',
              '- Times are model inference on this Mac (MPS); phone capture, transfer and JPEG decoding are excluded.', '',
              '## Files', '',
              '- `tables/` per-photo, per-material, PatchCore, sweep, timing and batch-1 comparison CSVs; `results.json`.',
              '- `overlays/size_*/trial_NN.jpg` model overlays; `runs/size_*/inspections/` full inspection JSON with exact masks.',
              '- `labels/reference_reviews_DRAFT.json` draft labels for Studio; `labels/draft_preview.jpg`.']
    (out / 'SUMMARY.md').write_text('\n'.join(lines) + '\n')
    print(f'Wrote {out / "SUMMARY.md"}')


def timing(args):
    """Fair speed comparison: all sizes loaded at once, size order shuffled per photo, repeated."""
    import random
    import torch
    from PIL import Image
    from gripper_cv.pipeline import InspectionPipeline

    manifest, rows = load_manifest(args.manifest)
    pipes = {s: InspectionPipeline.from_args(conf=0.75, device=args.device, imgsz=s) for s in args.sizes}
    device = next(iter(pipes.values())).device
    sync = torch.mps.synchronize if device.type == 'mps' else (lambda: None)
    rng = random.Random(20261124)
    samples = []
    first = Image.open(Path(args.raw) / rows[1]['image_file']).convert('RGB')
    for pipe in pipes.values():  # warm-up, excluded
        for _ in range(2):
            pipe.predict(first)
    for trial in sorted(rows):
        image = Image.open(Path(args.raw) / rows[trial]['image_file']).convert('RGB')
        for repeat in range(args.repeats):
            order = list(pipes); rng.shuffle(order)
            for size in order:
                sync(); t0 = time.perf_counter(); n = len(pipes[size].predict(image)); sync()
                samples.append({'size': size, 'trial': trial, 'repeat': repeat, 'detections': n,
                                'seconds': time.perf_counter() - t0})
    out = Path(args.output) / 'tables'
    write_csv(out / 'timing_interleaved_samples.csv', samples)
    summary = []
    for size in args.sizes:
        per_image = defaultdict(list)
        for s in samples:
            if s['size'] == size:
                per_image[s['trial']].append(s)
        medians = {t: statistics.median(x['seconds'] for x in v) for t, v in per_image.items()}
        one = [medians[t] for t, v in per_image.items() if v[0]['detections'] == 1]
        summary.append({'size': size, 'device': str(device), 'repeats': args.repeats,
                        **{'all_' + k: round(v, 1) for k, v in summarise_times(list(medians.values())).items() if k != 'n'},
                        'images': len(medians),
                        **{'one_pad_' + k: round(v, 1) for k, v in summarise_times(one).items() if k != 'n'},
                        'one_pad_images': len(one)})
    write_csv(out / 'timing_interleaved_summary.csv', summary)
    print(json.dumps(summary, indent=1))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest='command', required=True)
    t = sub.add_parser('timing')
    t.add_argument('--manifest', type=Path, required=True)
    t.add_argument('--output', type=Path, required=True)
    t.add_argument('--raw', type=Path, required=True)
    t.add_argument('--sizes', type=int, nargs='+', default=[768, 1024, 1280])
    t.add_argument('--repeats', type=int, default=3)
    t.add_argument('--device', default='auto')
    r = sub.add_parser('report')
    r.add_argument('--output', type=Path, required=True)
    for name in ('run', 'score'):
        p = sub.add_parser(name)
        p.add_argument('--manifest', type=Path, required=True)
        p.add_argument('--output', type=Path, required=True)
        p.add_argument('--sizes', type=int, nargs='+', default=[768, 1024, 1280])
        if name == 'run':
            p.add_argument('--raw', type=Path, required=True)
            p.add_argument('--conf', type=float, default=0.75)
            p.add_argument('--seg-threshold', type=float, default=0.5)
            p.add_argument('--device', default='auto')
            p.add_argument('--model-dir', type=Path,
                           help='model version folder, e.g. weights/v4 (default: the one in weights/active.json)')
        else:
            p.add_argument('--references', type=Path,
                           help='Studio reference_reviews.json, or the label editor export ZIP/folder')
            p.add_argument('--label-status', choices=['draft', 'reviewed'], default='draft')
    args = parser.parse_args()
    {'run': run, 'score': score, 'timing': timing, 'report': report}[args.command](args)


if __name__ == '__main__':
    main()
