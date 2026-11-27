"""Score every CV version against the owner-reviewed labels of one station session.

Uses scripts/evaluate_pipeline.py unchanged (box match IoU >= 0.5, full-image instance
pixel IoU, missed and extra regions included), the same protocol as
results/model_comparison: detected boxes at the station operating confidence 0.75 and at
0.25 (the earlier comparison's setting), and reference ("oracle") boxes, which measure the
U-Net on its own. Writes one JSON per run, then a Markdown summary with totals and a
per-material breakdown of the detected-box runs.
"""
import argparse
import collections
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
VERSIONS = ['synthetic_baseline', 'reviewed_v2', 'v3', 'v4']
NAMES = {'synthetic_baseline': 'Synthetic baseline', 'reviewed_v2': 'Reviewed-v2', 'v3': 'v3', 'v4': 'v4'}
MATERIAL = {'P': 'PLA', 'G': 'Grey resin', 'A': 'Flexible 80A', 'B': 'Flexible 50A'}


def iou(c):
    return c[0] / (c[0] + c[1] + c[2]) if sum(c) else None


def material(stem):
    """Material of a single-pad photo from its name (photo_04_G03 -> Grey resin); None otherwise."""
    tag = stem.split('_', 2)[-1]
    return MATERIAL.get(tag[0]) if '-' not in tag and tag[:1] in MATERIAL and tag[1:].isdigit() else None


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--dataset', type=Path, default=ROOT / 'data/field_tests/2026-11-26_cv_reviewed')
    parser.add_argument('--split', default='test_station_2026_11_26')
    parser.add_argument('--output', type=Path, default=ROOT / 'results/cv_versions_2026-11-26/scored')
    parser.add_argument('--device', default='auto')
    parser.add_argument('--confs', type=float, nargs='+', default=[0.75, 0.25])
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    runs = {}
    for version in VERSIONS:
        folder = ROOT / 'weights' / version
        for conf in args.confs + [None]:
            out = args.output / (f'{version}_detected_conf{conf:.2f}.json' if conf is not None else f'{version}_oracle.json')
            if not out.is_file():
                command = [sys.executable, str(ROOT / 'scripts/evaluate_pipeline.py'), '--dataset', str(args.dataset),
                           '--split', args.split, '--segmenter', str(folder / 'unet.pt'), '--output', str(out), '--device', args.device]
                command += ['--oracle-boxes'] if conf is None else ['--detector', str(folder / 'detector.pt'), '--conf', str(conf)]
                subprocess.run(command, check=True, capture_output=True, cwd=ROOT / 'scripts')
            runs[version, conf] = json.loads(out.read_text())
            print(version, conf, 'done', flush=True)

    f = lambda v: '—' if v is None else f'{v:.3f}'
    lines = ['# CV versions scored against the reviewed labels, 26 November 2026 session', '',
             f'Dataset `{args.dataset.relative_to(ROOT)}` (26 photos, 22 pads, owner-reviewed in the label editor). '
             'Protocol `scripts/evaluate_pipeline.py`: box match IoU ≥ 0.5, full-image instance IoU (missed and extra regions count). '
             '"Reference boxes" gives the U-Net the labelled boxes, so it measures segmentation alone. '
             'v4 was trained on station photos of these physical pads (different photos); the other versions never saw the station.', '']
    summary = {}
    for conf in args.confs:
        lines += [f'## Detector confidence {conf}', '',
                  '| Version | Precision | Recall | TP / FP / FN | Non-pad photos with a box | Body IoU | Contact IoU | Contact IoU, reference boxes |',
                  '| --- | ---: | ---: | --- | --- | ---: | ---: | ---: |']
        for version in VERSIONS:
            det, ora = runs[version, conf], runs[version, None]
            d = det['detections']
            row = {'precision': d.get('precision'), 'recall': d.get('recall'), 'tp': d.get('tp'), 'fp': d.get('fp'), 'fn': d.get('fn'),
                   'negative_images': det['negative_images'], 'negative_images_with_detections': det['negative_images_with_detections'],
                   'body_iou': det['component']['iou'], 'contact_iou': det['contact']['iou'], 'contact_iou_reference_boxes': ora['contact']['iou'],
                   'body_iou_reference_boxes': ora['component']['iou']}
            summary[f'{version}@{conf}'] = row
            lines.append(f'| {NAMES[version]} | {f(row["precision"])} | {f(row["recall"])} | {row["tp"]} / {row["fp"]} / {row["fn"]} | '
                         f'{row["negative_images_with_detections"]}/{row["negative_images"]} | {f(row["body_iou"])} | {f(row["contact_iou"])} | '
                         f'{f(row["contact_iou_reference_boxes"])} |')
        lines.append('')
    # per-material contact IoU (single-pad photos), detected boxes at the operating confidence and reference boxes
    conf = args.confs[0]
    lines += [f'## Contact IoU by material (single-pad photos; detected boxes at {conf} / reference boxes)', '',
              '| Version | ' + ' | '.join(MATERIAL.values()) + ' |', '| --- |' + ' ---: |' * len(MATERIAL)]
    for version in VERSIONS:
        cells = []
        for name in MATERIAL.values():
            pair = []
            for key in (conf, None):
                total = [0, 0, 0]
                for r in runs[version, key]['images']:
                    if material(Path(r['image']).stem) == name:
                        total = [a + b for a, b in zip(total, r['contact_counts_tp_fp_fn'])]
                pair.append(f(iou(total)))
            cells.append(' / '.join(pair))
        lines.append(f'| {NAMES[version]} | ' + ' | '.join(cells) + ' |')
    lines.append('')
    (args.output / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    (args.output / 'SCORED.md').write_text('\n'.join(lines) + '\n')
    print('\n'.join(lines))


if __name__ == '__main__':
    main()
