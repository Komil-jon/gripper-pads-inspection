"""Build the single file Colab needs to train v4: code + datasets + starting model.

Contents: every Git-tracked file except bulky folders the training does not use,
data/{synthetic_v1, real_v1_reviewed, real_v2_reviewed, real_v3_reviewed} and
weights/synthetic_baseline (v4 starts from it, exactly like v3). JPEG/PNG are stored
without recompression. Writes <output> and <output>.sha256.
"""
import argparse
import hashlib
from pathlib import Path
import subprocess
import zipfile

ROOT = Path(__file__).resolve().parents[1]
DATASETS = ['data/synthetic_v1', 'data/real_v1_reviewed', 'data/real_v2_reviewed', 'data/real_v3_reviewed']
SKIP_PREFIXES = ('data/', 'weights/', 'results/', 'runs/', 'outputs/', 'hardware/', 'android/', 'assets/', 'docs/')
KEEP = {'docs/model-versions.md', 'docs/real-v3-dataset.md'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=Path.home() / 'Downloads/Gripper_CV_v4_bundle.zip')
    args = parser.parse_args()
    tracked = subprocess.run(['git', 'ls-files'], cwd=ROOT, capture_output=True, text=True, check=True).stdout.split('\n')
    files = [f for f in tracked if f and (not f.startswith(SKIP_PREFIXES) or f in KEEP)]
    files += ['data/dataset_catalog.json']
    for folder in DATASETS + ['weights/synthetic_baseline', 'data/manifests']:
        files += [p.relative_to(ROOT).as_posix() for p in sorted((ROOT / folder).rglob('*')) if p.is_file()]
    stored = ('.jpg', '.jpeg', '.png', '.pt', '.zip')
    with zipfile.ZipFile(args.output, 'w') as z:
        for name in sorted(set(files)):
            path = ROOT / name
            if path.is_file() and not path.is_symlink():
                z.write(path, 'repo/' + name, zipfile.ZIP_STORED if name.lower().endswith(stored) else zipfile.ZIP_DEFLATED)
    digest = hashlib.sha256(args.output.read_bytes()).hexdigest()
    Path(str(args.output) + '.sha256').write_text(f'{digest}  {args.output.name}\n')
    print(f'{args.output} ({args.output.stat().st_size / 1e6:.0f} MB, {len(set(files))} files)\nSHA-256 {digest}')


if __name__ == '__main__':
    main()
