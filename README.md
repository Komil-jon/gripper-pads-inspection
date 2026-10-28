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
- No model trained and no real-world accuracy result yet.

## Read first

- [Logbook](docs/FYP-logbook.md)
- [Training options and recommendation](docs/training-options.md)
- [Why masks look black](docs/mask-format.md)
- [Dataset location and preparation](data/README.md)
- [Validation results](docs/dataset_validation_v1.json)

The proposed model is a small pretrained YOLO detector plus a compact crop-based U-Net. This is a recommendation for review, not a recorded final model choice.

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
