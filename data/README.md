# Dataset location

The complete dataset is stored separately from Git history in `Gripper_dataset_v1_600_images.zip`. Its exact SHA-256 is in `dataset_manifest.json`. The archive was delivered with the project conversation; there is no public dataset download URL yet.

Extract it and place its `data/` contents under `data/synthetic_v1/` in this repository, or supply the external location to the data tools. Place the supplied STL/background `assets/` directory at the repository root only if regenerating scenes. Both locations are ignored by Git.

The repository contains three small example scenes, raw ID masks, colour previews and the validation report. Training has not started.

To prepare detection labels without converting or damaging the bitmap masks:

```bash
python scripts/prepare_detection_data.py --dataset data/synthetic_v1 --output data/prepared_detection
```

By default images are symlinked. Use `--copy-images` for a portable independent copy. This export has only one detector class (`target_fingertip`); contact-surface annotations are not additional detections. Original mask/COCO files are retained for the segmentation stage.
