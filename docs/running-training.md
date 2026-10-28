# Run the CV pipeline
28 October 2026. The code has small CPU smoke tests; full dataset training has not been run on the owner's Mac or Colab.

## What is implemented

1. YOLO11n detector, fine-tuned from official pretrained weights, with one class: `target_fingertip`.
2. A U-Net with an ImageNet-pretrained ResNet-18 encoder. Its two independent sigmoid outputs are the component and its visible contact face. The encoder checkpoint is loaded through Torchvision.
3. Per-instance crops with aspect-preserving padding, nearest-neighbour mask resizing, modest box jitter and joint flips/90° rotations. Hardware crops provide all-zero targets; backside pads provide a component target and an empty contact target.
4. BCE plus foreground Dice loss, with a small contact-within-component penalty. Inference clips contact predictions to the predicted component mask; evaluation reports this as part of the pipeline, not physical ground truth.
5. Full-resolution reprojection, prediction overlays, and oracle-box versus detector-box evaluation. Missed ground-truth instances contribute false-negative pixels; unmatched predictions contribute false-positive pixels.

## Mac setup

Use a dedicated Python environment. Python 3.11 or 3.12 is a practical starting point. The commands below run from the repository root.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-train.txt
python -m unittest discover -s tests -v
```

Place the supplied dataset under `data/synthetic_v1/`, or substitute its actual path. Prepare the one-class detector data:

```bash
python scripts/prepare_detection_data.py --dataset data/synthetic_v1 --output data/prepared_detection
```

`--device auto` selects CUDA, then Apple MPS if available, then CPU. Use `--device mps` to require MPS and fail clearly if unavailable. There is no measured M4 training benchmark yet; the owner's M4 chip is confirmed but RAM/model details are not.

## Time a short run first

These use the complete training/validation data and intended input sizes, not the tiny development smoke samples.

```bash
python scripts/train_detector.py --data data/prepared_detection/pads.yaml --output runs/detector_benchmark --epochs 3 --batch 4 --size 768 --device auto
python scripts/train_segmenter.py --dataset data/synthetic_v1 --output runs/unet_benchmark --epochs 3 --batch 8 --size 256 --device auto
```

`epoch_timing.json` and `timing.json` project a 100-epoch run from epochs after the first. This is a planning estimate for the same hardware/data/batch, not a guaranteed runtime. Setup and downloads are additional. If memory is insufficient, lower the batch size and rerun the benchmark.

Unmeasured planning ranges for up to 100 epochs each:

| Hardware assumption | Detector, 768-pixel inputs | U-Net, 256-pixel crops |
| --- | --- | --- |
| M4 MacBook using MPS | 1–4 hours | 30–120 minutes |
| Free Colab assigned a T4-class GPU | 20–60 minutes | 10–40 minutes |

Actual times can fall outside these ranges. Memory, Mac Air/Pro cooling, GPU allocation, data loading, validation and checkpoint transfer affect runtime. Early stopping may shorten a run. Google does not guarantee free GPU availability/type; its FAQ gives an at-most-12-hour free runtime subject to availability and usage, not a guaranteed training session.

Primary Colab source checked: https://research.google.com/colaboratory/intl/en-GB/faq.html

## Full runs

```bash
python scripts/train_detector.py --data data/prepared_detection/pads.yaml --output runs/detector --epochs 100 --batch 4 --size 768 --device auto
python scripts/train_segmenter.py --dataset data/synthetic_v1 --output runs/unet --epochs 100 --batch 8 --size 256 --device auto
```

Use a new output directory for a new experiment. Both scripts save `last.pt` and `best.pt`. The U-Net's `best.pt` is a lighter inference checkpoint; use `last.pt` for optimizer-state resumption. Add `--backup-dir /path/to/persistent/backup` to copy checkpoints every five epochs and at completion. On Colab this backs up to Drive; up to five epochs may be lost after a sudden VM termination.

Resume a full run with `--resume path/to/last.pt` and the original data/settings. U-Net `--epochs` is the desired total epoch count. Do not resume a three-epoch benchmark as the main experiment. Resume restores model, optimizer and epoch, not a promise of bit-identical augmentation order.

## Colab

Open `notebooks/train_colab.ipynb`. In Google Drive, create **My Drive/FYP/inputs** and upload the original `Gripper_dataset_v1_600_images.zip` and the current `Gripper_CV_code.zip` there, without extracting or renaming them. The code ZIP is supplied alongside the notebook; it contains the Git-tracked CV source, not the large dataset or model checkpoints. Do not use the older `Gripper_repository_ready.zip`.

Select a GPU runtime, choose Run all and approve the Drive mount. No GitHub token or public sharing is required. The notebook checks the dataset SHA-256, copies both ZIPs to the VM and extracts them locally. It saves checkpoints under **My Drive/FYP/runs/<run ID>** every five epochs and at completion, along with source provenance and final evaluation outputs.

**Run all trains both full models by default**, after three-epoch benchmarks. Set `RUN_FULL_TRAINING=False` for benchmark only. The notebook is syntax and local-setup checked; it has not been executed in Colab here. Do not use Run all to resume an interrupted run: it creates a fresh run. For a detector resumed in a new VM, restore its original absolute data/output paths (recorded inside the checkpoint settings) or adapt them before starting; a new timestamped notebook setup alone does not restore those old paths.

## Evaluate and predict

```bash
python scripts/evaluate_pipeline.py --dataset data/synthetic_v1 --detector runs/detector/weights/best.pt --segmenter runs/unet/best.pt --output runs/evaluation_detected.json --device auto
python scripts/evaluate_pipeline.py --dataset data/synthetic_v1 --segmenter runs/unet/best.pt --oracle-boxes --output runs/evaluation_oracle.json --device auto
python scripts/predict.py --image /path/to/photo.jpg --detector runs/detector/weights/best.pt --segmenter runs/unet/best.pt --output runs/prediction --device auto
```

The evaluator reports thresholded detection precision/recall and per-instance pixel IoU/Dice at original resolution. Its thresholded detection results are not AP. Oracle-box results isolate mask prediction; they do not measure the detector. Synthetic test scores are diagnostic. Reserve labelled independent real captures for project performance claims and compare synthetic-only, real-only and synthetic-then-real fine-tuning before laser use.

This pipeline does not yet detect damage, assess usability, calibrate millimetres, or command the scanner.
