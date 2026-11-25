"""Evaluate every installed model version on the real test splits with one protocol.

Uses scripts/evaluate_pipeline.py unchanged (detection at confidence 0.25, box match
IoU >= 0.5, full-image instance pixel IoU), in two modes: detected boxes (whole
pipeline) and reference ("oracle") boxes (segmentation on its own). Writes one JSON per
run and a combined CSV/Markdown table. Test sets measure different conditions and are
never pooled.
"""
import argparse
import csv
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
VERSIONS = ['synthetic_baseline', 'reviewed_v2', 'v3', 'v4']  # first mixed excluded: trained on unreviewed draft labels
# v4 trained on every batch 3 photo, including the original station test: scoring it there would be in-sample
IN_SAMPLE = {('v4', 'test_real_v3')}
TESTS = [('real_v1_reviewed', 'test_real', 'Hand-held, batch 1 (17 photos)'),
         ('real_v2_reviewed', 'test_real_v2', 'Hand-held, batch 2 (21 photos)'),
         ('real_v3_original_test_view', 'test_real_v3', 'Conveyor station, batch 3 (19 photos of 8 pads; earlier models never trained on them)')]


def station_view(output):
    """Linked copy of real_v3_reviewed with the ORIGINAL frozen test assignment (19 photos).

    Those photos joined v4 training on 25 November; models trained before then never saw
    them, so they remain a fair station test for the earlier versions only.
    """
    source = ROOT / 'data/real_v3_reviewed'
    view = output / 'real_v3_original_test_view'
    original = json.loads((ROOT / 'data/manifests/real_v3_split.json').read_text())['original_frozen_split']
    view.mkdir(parents=True, exist_ok=True)
    for name in ('images', 'metadata', 'all_components', 'target_instances', 'contact_instances'):
        link = view / name
        if not link.exists():
            link.symlink_to(source / name)
    coco = json.loads((source / 'annotations_coco.json').read_text())
    for image in coco['images']:
        image['split'] = original[Path(image['file_name']).stem]
    (view / 'annotations_coco.json').write_text(json.dumps(coco))
    return view


def summary(result):
    d = result.get('detections', {})
    def iou(part):
        value = result.get(part, {})
        return value.get('iou') if isinstance(value, dict) else None
    return {'precision': d.get('precision'), 'recall': d.get('recall'), 'tp': d.get('tp'), 'fp': d.get('fp'), 'fn': d.get('fn'),
            'body_iou': iou('component'), 'contact_iou': iou('contact'),
            'negative_images_with_detections': result.get('negative_images_with_detections'),
            'negative_images': result.get('negative_images')}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--versions', nargs='+', default=VERSIONS)
    parser.add_argument('--output', type=Path, default=ROOT / 'results/model_comparison')
    parser.add_argument('--device', default='auto')
    parser.add_argument('--confs', type=float, nargs='+', default=[0.25, 0.75],
                        help='0.25 = protocol of the earlier comparison; 0.75 = frozen station operating point')
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    rows = []
    for version in args.versions:
        folder = ROOT / 'weights' / version
        for dataset, split, label in TESTS:
            if (version, split) in IN_SAMPLE:
                continue
            for mode, conf in [('detected', c) for c in args.confs] + [('oracle', None)]:
                out = args.output / (f'{split}_{version}_detected_conf{conf:.2f}.json' if conf is not None else f'{split}_{version}_oracle.json')
                if not out.is_file():
                    data = station_view(args.output) if dataset == 'real_v3_original_test_view' else ROOT / 'data' / dataset
                    command = [sys.executable, str(ROOT / 'scripts/evaluate_pipeline.py'), '--dataset', str(data),
                               '--split', split, '--segmenter', str(folder / 'unet.pt'), '--output', str(out), '--device', args.device]
                    command += ['--oracle-boxes'] if mode == 'oracle' else ['--detector', str(folder / 'detector.pt'), '--conf', str(conf)]
                    subprocess.run(command, check=True, capture_output=True, cwd=ROOT / 'scripts')
                result = json.loads(out.read_text())
                rows.append({'test_set': split, 'conditions': label, 'version': version, 'mode': mode, 'confidence': conf, **summary(result)})
                print(version, split, mode, conf, {k: rows[-1][k] for k in ('precision', 'recall', 'body_iou', 'contact_iou')}, flush=True)
    with (args.output / 'comparison.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    f = lambda v: '—' if v is None else f'{v:.3f}'
    lines = ['# Model versions on the real test sets', '',
             'Protocol: `scripts/evaluate_pipeline.py`, box match IoU ≥ 0.5, full-image instance IoU (missed and extra regions included). '
             'Confidence 0.25 repeats the earlier comparison; 0.75 is the frozen station operating point. "Reference boxes" gives the U-Net '
             'the labelled boxes, measuring segmentation alone. Test sets measure different conditions and are not pooled.', '']
    for _, split, label in TESTS:
        lines += [f'## {label}', '']
        for conf in args.confs:
            lines += [f'Detector confidence {conf}:', '', '| Version | Precision | Recall | TP / FP / FN | Body IoU | Contact IoU | Contact IoU, reference boxes |',
                      '| --- | ---: | ---: | --- | ---: | ---: | ---: |']
            for version in args.versions:
                if (version, split) in IN_SAMPLE:
                    lines.append(f'| {version} | not scored: these photos are in its training data | | | | | |')
                    continue
                det = next(r for r in rows if r['test_set'] == split and r['version'] == version and r['confidence'] == conf)
                ora = next(r for r in rows if r['test_set'] == split and r['version'] == version and r['mode'] == 'oracle')
                lines.append(f'| {version} | {f(det["precision"])} | {f(det["recall"])} | {det["tp"]} / {det["fp"]} / {det["fn"]} | '
                             f'{f(det["body_iou"])} | {f(det["contact_iou"])} | {f(ora["contact_iou"])} |')
            lines.append('')
    (args.output / 'COMPARISON.md').write_text('\n'.join(lines) + '\n')


if __name__ == '__main__':
    main()
