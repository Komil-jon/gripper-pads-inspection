# Gripper pads inspection

BEng final-year project: camera-guided inspection of robotic gripper components, with later laser measurement and functional testing.

Current work: detect selected fingertip designs and localise their visible contact surfaces. Crack/scratch assessment, camera-to-laser mapping and functional severity thresholds are later stages.

## Status — 28 October 2026

- Approximately 100 initial phone scenes acquired; real-image annotations are still needed.
- Ten target CAD designs and five related hardware designs supplied.
- Contact surfaces reviewed and confirmed by the project owner.
- 12-scene pilot reviewed, then 600 synthetic images generated at 1024 × 768.
- 910 target instances, 91 per design; 738 visible contact masks; 90 negative scenes.
- All image/mask files and COCO annotation round trips checked.
- Two-stage training/inference code implemented and tiny CPU smoke-tested. Full training on the owner’s Mac/Colab and real-world evaluation are still pending.

## Read first

- [Logbook](docs/FYP-logbook.md)
- [Training options and recommendation](docs/training-options.md)
- [Why masks look black](docs/mask-format.md)
- [Dataset location and preparation](data/README.md)
- [Validation results](docs/dataset_validation_v1.json)

The owner approved proceeding with a pretrained YOLO11n detector plus a ResNet-18-encoder U-Net. Both training stages, inference and full-resolution evaluation are implemented. Tiny smoke-test checkpoints are development checks, not project performance results.

[Run locally or on Colab](docs/running-training.md) · [Colab notebook](notebooks/train_colab.ipynb)

[Open in Colab](https://colab.research.google.com/github/Komil-jon/gripper-pads-inspection/blob/main/notebooks/train_colab.ipynb) — private-repository access may require signing in to GitHub; the notebook uses ZIP uploads for source/data.

![Dataset label examples](docs/dataset_preview.jpg)

## Small data tools

```bash
python -m pip install -r requirements-data.txt
python scripts/inspect_masks.py --dataset /path/to/gripper_dataset_v1/data --output mask_previews
python scripts/prepare_detection_data.py --dataset /path/to/gripper_dataset_v1/data --output data/prepared_detection
python -m unittest discover -s tests -v
```

The original PNGs store integer instance IDs. Coloured previews are for viewing only. Component and contact masks overlap by design and are linked per instance.

## Generation code

`scripts/build_dataset.py` reproduces the executed Linux/EGL generation. `configs/confirmed_contact_faces.json` records original STL face indices with source hashes. Source assets and full rendered data are intentionally external to Git history.

`scripts/render_in_blender.py` is an optional native Blender re-renderer. It was syntax checked but has not been executed on the owner's Mac. It requires the source assets and the full scene plan/metadata in the locations described in `data/README.md`. Do not mix new Blender images with masks from the delivered EGL render.

The generated scene plan, material variations and scripts were prepared with AI assistance; the owner supplied the CAD/real images, reviewed the contact faces and approved the pilot. This log records the actual scope and checks without claiming training or physical validation that has not occurred.


## Real photographs, comparison and live demo

- [Real dataset/protocol](docs/real-data-experiment.md): 100 assistant-drafted photo labels, frozen layout splits and 13 review-only cases.
- [Measured baseline results](docs/real-baseline-results.md): synthetic versus held-out real performance; real scores remain provisional pending independent label review.
- [Laptop camera demo](docs/webcam-demo.md): uses the trained models locally; no camera frames are uploaded.
- [Mixed-data Colab comparison](notebooks/compare_real_mixed.ipynb): adapts a copy of the completed synthetic baseline, then evaluates the same real test set. Full mixed adaptation has not been run yet.
