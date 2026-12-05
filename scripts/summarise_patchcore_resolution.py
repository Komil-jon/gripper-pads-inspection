"""Compare PatchCore memory banks (batches 1+2, 1+2+3, 2+3) at several input sizes on the
26 November station session (22 reviewed faces, 3 scratched Flexible 80A pads).

Reads results/patchcore_comparison/scores_station_2026-11-26_<name>.json written by
score_station_session_patchcore.py and writes resolution_comparison.md beside them.
AUROC: probability that a scratched face outscores an undamaged one (threshold-free).
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'results/patchcore_comparison'
SETS = {'b12': 'batches 1+2', 'b123': 'batches 1+2+3', 'b23': 'batches 2+3'}
SIZES = [192, 256, 384, 512]


def name(s, size):
    return s if size == 256 else f'{s}_s{size}'


def auroc(pos, neg):
    pairs = [(p > n) + 0.5 * (p == n) for p in pos for n in neg]
    return sum(pairs) / len(pairs)


def main():
    lines = ['# PatchCore input size and memory bank, 26 Nov station session', '',
             'Test: 22 reviewed contact faces (3 scratched Flexible 80A, 19 undamaged), no test photo in any memory bank. '
             'Limits per model from its own held-out undamaged faces: damaged = maximum, check = 75th percentile. '
             '256-pixel batches 1+2 is the v3 model built on Colab; every other model was built locally with the same settings.', '',
             '| Memory bank | Size (px) | AUROC | AUROC without Flexible 50A | Scratches damaged / check / pass | Undamaged pass / check / damaged | Limits (check / damaged) |',
             '| --- | ---: | ---: | ---: | --- | --- | --- |']
    rows = []
    for s, label in SETS.items():
        for size in SIZES:
            path = OUT / f'scores_station_2026-11-26_{name(s, size)}.json'
            if not path.is_file():
                continue
            d = json.loads(path.read_text())
            sc = [r for r in d['surfaces'] if r['condition'] == 'damaged']
            un = [r for r in d['surfaces'] if r['condition'] == 'intact']
            a = auroc([r['score'] for r in sc], [r['score'] for r in un])
            a50 = auroc([r['score'] for r in sc], [r['score'] for r in un if r['material'] != 'Flexible 50A'])
            sb = [sum(r['band'] == b for r in sc) for b in ('damaged', 'check', 'pass')]
            ub = [sum(r['band'] == b for r in un) for b in ('pass', 'check', 'damaged')]
            rows.append((s, size, a, a50, sb, ub))
            lines.append(f"| {label} | {size} | {a:.3f} | {a50:.3f} | {sb[0]} / {sb[1]} / {sb[2]} | {ub[0]} / {ub[1]} / {ub[2]} | "
                         f"{d['check_limit']:.2f} / {d['damaged_limit']:.2f} |")
    (OUT / 'resolution_comparison.md').write_text('\n'.join(lines) + '\n')
    print('\n'.join(lines))


if __name__ == '__main__':
    main()
