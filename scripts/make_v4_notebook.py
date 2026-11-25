"""Write notebooks/train_v4_colab.ipynb (kept as code so the notebook stays reviewable)."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

INTRO = """# Train v4: add the conveyor-station photos (real batch 3)
**Runtime → Change runtime type → T4 GPU, then Runtime → Run all.** Before that, upload **`Gripper_CV_v4_bundle.zip`** to `My Drive/FYP/inputs/` (one file: code, all datasets and the starting model).

**Same recipe as v3; only the data changes**, so a v3 → v4 difference can be put down to the station photos:
fresh fine-tune from the synthetic-only baseline, 50 epochs max, patience 12, learning rate 5e-5, detector input 768, real training photos repeated 4× (sampling weight only).

* Training: synthetic train (480) + real train: batch 1 (56) + batch 2 (77) + batch 3 (78 station photos, including 12 non-target photos).
* Selection only (never trained on): **val_real = 14 batch-1 + 9 station photos**. The U-Net checkpoint uses contact Dice; the detector operating confidence uses F0.5.
* No test set here: models are compared later on the same photos on one machine (the hand-held test sets plus a fresh station session).

At the end everything needed is in **`My Drive/FYP/runs/<run>/Gripper_v4_results.zip`**: download that one file."""

SETUP = """from pathlib import Path
from datetime import datetime, timezone
import hashlib, json, os, shutil, subprocess, sys, zipfile
import torch
SMOKE = os.environ.get('GRIPPER_SMOKE') == '1'   # local end-to-end check only; leave unset in Colab
if SMOKE:
    DRIVE = Path(os.environ['GRIPPER_DRIVE'])
    DEVICE, EPOCHS, PATIENCE = ('mps' if torch.backends.mps.is_available() else 'cpu'), 1, 1
else:
    from google.colab import drive
    assert torch.cuda.is_available(), 'Select a T4 GPU runtime (Runtime -> Change runtime type), then Run all again.'
    drive.mount('/content/drive')
    DRIVE = Path('/content/drive/MyDrive/FYP')
    DEVICE, EPOCHS, PATIENCE = 'cuda', 50, 12
LEARNING_RATE, REAL_TRAIN_REPEAT, DETECTOR_SIZE = 5e-5, 4, 768
RUN_ID = 'v4_' + datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S_%f')
WORK = (Path(os.environ['GRIPPER_WORK']) if SMOKE else Path('/content/gripper_v4')) / RUN_ID
BACKUP = DRIVE / 'runs' / RUN_ID
WORK.mkdir(parents=True, exist_ok=False)
BACKUP.mkdir(parents=True, exist_ok=False)
print('Run', RUN_ID, 'device', DEVICE)"""

UNPACK = """BUNDLE = DRIVE / 'inputs' / 'Gripper_CV_v4_bundle.zip'
if not BUNDLE.is_file():
    raise FileNotFoundError(f'Upload Gripper_CV_v4_bundle.zip to {BUNDLE.parent} first')
local = WORK / BUNDLE.name
shutil.copy2(BUNDLE, local)
bundle_sha256 = hashlib.sha256(local.read_bytes()).hexdigest()
print('Bundle SHA-256', bundle_sha256)
with zipfile.ZipFile(local) as archive:
    for member in archive.infolist():
        if not (WORK / member.filename).resolve().is_relative_to(WORK.resolve()):
            raise ValueError('Unsafe path in bundle')
    archive.extractall(WORK)
local.unlink()
ROOT = WORK / 'repo'
DATA_ROOT = ROOT / 'data'
BASE_DET, BASE_SEG = ROOT / 'weights/synthetic_baseline/detector.pt', ROOT / 'weights/synthetic_baseline/unet.pt'
def run(script, args, **kw):
    subprocess.run([sys.executable, str(ROOT / 'scripts' / script), *map(str, args)], cwd=ROOT / 'scripts', check=True, **kw)
if not SMOKE:
    subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', '-r', str(ROOT / 'requirements-train.txt')], check=True)
run('validate_datasets.py', ['--datasets-only'])   # every image, mask and split checked against its recorded hash"""

DATASET = """DATA = WORK / 'mixed_v4'
run('build_mixed_dataset.py', ['--synthetic', DATA_ROOT / 'synthetic_v1',
    '--real', DATA_ROOT / 'real_v1_reviewed', DATA_ROOT / 'real_v2_reviewed', DATA_ROOT / 'real_v3_reviewed',
    '--output', DATA, '--real-train-repeat', REAL_TRAIN_REPEAT, '--split-alias', 'val_real_v3=val_real'])
DETECTION = WORK / 'detection_data'
run('prepare_detection_data.py', ['--dataset', DATA, '--output', DETECTION, '--val-split', 'val_real', '--test-split', 'test_real'])
for name in ['dataset_report.json']:
    shutil.copy2(DATA / name, BACKUP / name)
shutil.copy2(DETECTION / 'conversion_report.json', BACKUP / 'detection_conversion_report.json')
print((DETECTION / 'conversion_report.json').read_text())"""

TRAIN_MD = """## Train (checkpoints are backed up to Drive while training)
If Colab disconnects, Run all again: it starts a new run folder and the old one stays in Drive."""

TRAIN = """run('train_detector.py', ['--data', DETECTION / 'pads.yaml', '--model', BASE_DET,
    '--output', WORK / 'detector', '--epochs', EPOCHS, '--patience', PATIENCE,
    '--batch', 8, '--size', DETECTOR_SIZE, '--device', DEVICE, '--lr', LEARNING_RATE,
    '--backup-dir', BACKUP / 'detector'])
run('train_segmenter.py', ['--dataset', DATA, '--init-checkpoint', BASE_SEG,
    '--output', WORK / 'unet', '--epochs', EPOCHS, '--patience', PATIENCE,
    '--batch', 16, '--size', 256, '--device', DEVICE, '--lr', LEARNING_RATE,
    '--val-split', 'val_real', '--selection-metric', 'contact_dice',
    '--backup-dir', BACKUP / 'unet'] + (['--limit', 40] if SMOKE else []))
V4_DET = next((WORK / 'detector').rglob('best.pt'))
V4_SEG = WORK / 'unet' / 'best.pt'
print(V4_DET, V4_SEG)"""

THRESH = """# Operating confidence from validation only (F0.5 favours precision, as for v3).
run('select_detector_threshold.py', ['--dataset', DATA, '--detector', V4_DET, '--split', 'val_real', '--beta', .5,
    '--device', '0' if DEVICE == 'cuda' else DEVICE, '--output', WORK / 'validation_threshold.json'])
print(json.loads((WORK / 'validation_threshold.json').read_text())['selected_confidence'])"""

PACK = """results = WORK / 'Gripper_v4_results'
(results / 'weights').mkdir(parents=True)
shutil.copy2(V4_DET, results / 'weights' / 'detector.pt')
shutil.copy2(V4_SEG, results / 'weights' / 'unet.pt')
for path in [WORK / 'validation_threshold.json', DATA / 'dataset_report.json', DETECTION / 'conversion_report.json']:
    shutil.copy2(path, results / path.name)
for folder in ['detector', 'unet']:
    for path in (WORK / folder).rglob('*'):
        if path.is_file() and path.suffix in ('.csv', '.json', '.png', '.yaml') :
            target = results / folder / path.relative_to(WORK / folder)
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(path, target)
record = {'run_id': RUN_ID, 'bundle_sha256': bundle_sha256, 'device': DEVICE,
          'gpu': torch.cuda.get_device_name(0) if DEVICE == 'cuda' else None, 'smoke_test': SMOKE,
          'recipe': {'epochs_max': EPOCHS, 'patience': PATIENCE, 'learning_rate': LEARNING_RATE,
                     'real_train_repeat': REAL_TRAIN_REPEAT, 'detector_size': DETECTOR_SIZE,
                     'start': 'synthetic baseline (as v3)', 'validation': 'val_real = 14 batch-1 + 9 station photos'},
          'sha256': {name: hashlib.sha256((results / 'weights' / name).read_bytes()).hexdigest() for name in ['detector.pt', 'unet.pt']}}
(results / 'run_record.json').write_text(json.dumps(record, indent=2))
archive = shutil.make_archive(str(WORK / 'Gripper_v4_results'), 'zip', results)
shutil.copy2(archive, BACKUP / 'Gripper_v4_results.zip')
print('DONE. Download this one file:', BACKUP / 'Gripper_v4_results.zip')
print(json.dumps(record, indent=2))"""


def cell(kind, text):
    source = [line + '\n' for line in text.split('\n')]
    source[-1] = source[-1].rstrip('\n')
    base = {'cell_type': kind, 'metadata': {}, 'source': source}
    return base | ({'execution_count': None, 'outputs': []} if kind == 'code' else {})


def main():
    cells = [cell('markdown', INTRO), cell('code', SETUP), cell('code', UNPACK), cell('code', DATASET),
             cell('markdown', TRAIN_MD), cell('code', TRAIN), cell('code', THRESH), cell('code', PACK)]
    notebook = {'cells': cells, 'metadata': {'accelerator': 'GPU', 'colab': {'provenance': []},
                                             'kernelspec': {'display_name': 'Python 3', 'name': 'python3'},
                                             'language_info': {'name': 'python'}},
                'nbformat': 4, 'nbformat_minor': 0}
    out = ROOT / 'notebooks/train_v4_colab.ipynb'
    out.write_text(json.dumps(notebook, indent=1) + '\n')
    print(out)


if __name__ == '__main__':
    main()
