# Gripper pads inspection

BEng final-year project: camera-guided inspection of robotic gripper components, with later laser measurement and functional testing.

Current work: detect selected fingertip designs, localise their visible contact
surfaces and develop calibrated camera-to-conveyor scan planning. Live laser
acquisition, physical repeatability and functional severity thresholds remain to
be validated.

## Field test at 35 cm and station pilot — 24 November 2026

[Results](results/field_test_2026-11-24_35cm/SUMMARY.md) · [data and Studio review steps](docs/field-test-35cm.md) · [bench calibration procedure](docs/integration/station-calibration-procedure.md).
50 phone photos with the camera at the scanner working distance: 36 physical specimens (3 scratched Flexible 80A v2 pads, 3 repeat views) and 11 non-target photos, analysed at detector inputs 768/1024/1280 with thresholds unchanged. Limits: one session; three damaged pads only; reference boxes/outlines are unreviewed drafts, so precision/recall and IoU stay provisional until the owner's review. Station calibration and the 40-run positioning pilot are planned, not yet measured.

## Condition and force-capacity methods — 16 November 2026

[Research shortlist and experiment plan](docs/condition-assessment-methods.md):
scan-to-CAD registration, measured damage geometry, friction/soft-contact models,
material-specific FEA and experimental force regression. Includes primary sources,
required material/load records and validation steps. The existing anomaly score
does not predict strength; force-capacity models remain proposed work.

## Inspection studio — 16 November 2026

Double-click **`Start_studio.command`** for the local camera-to-results dashboard
at [127.0.0.1:8771](http://127.0.0.1:8771). It uses the existing trained CV models,
uses solid Plans charcoal/gold colours, consistent icons and separate Control,
Scan & results, Saved runs and Calibration tabs. It supports camera capture,
two-mark stop-line calibration, faster camera-checked approach, slower steady
scan planning, bounded Arduino commands, scan-profile import, interactive
3D/height/profile views and saved export bundles. Starts in simulation with no devices opened. Direct
scanCONTROL acquisition still needs its matching SDK. [Studio guide](docs/integration/studio.md).

```bash
.venv/bin/python scripts/station/studio_server.py --open
```

## Station integration — 13 November 2026

[Camera → conveyor → scan guide](docs/integration/README.md): a separate station
package now maps full-pad silhouettes to belt coordinates, plans positioning and
slow scans at a provisional 100 mm camera-to-laser offset, and exports simulated
profiles. Includes camera calibration/check tools, bounded Arduino/TB6600 firmware
and an explicit live conveyor move command after measured calibration. The example
is uncalibrated; live scanCONTROL acquisition and physical repeatability validation
are still pending. [scanCONTROL 2700/100 software-control evidence](docs/integration/scancontrol-2700.md).

```bash
.venv/bin/python scripts/station/plan_scan.py --record examples/station/single_pad.json --output outputs/station/demo-plan.json
.venv/bin/python scripts/station/simulate_scan.py --plan outputs/station/demo-plan.json --output outputs/station/demo-scan-001
```

## Complete datasets — 15 November 2026

All **798 images** and their COCO annotations, instance/contact masks, metadata
and frozen splits are now in this repository: [600 synthetic](data/synthetic_v1/),
[100 reviewed real batch 1](data/real_v1_reviewed/) and
[98 reviewed real batch 2](data/real_v2_reviewed/). The original draft labels,
saved review edits, batch-2 collection metadata and synthetic source assets are
also retained. [Dataset guide and provenance](data/README.md).

```bash
python scripts/validate_datasets.py
```


## Status — 3 November 2026

- Collected a second real batch of 98 guided Android photos (real_v2, Flexible 50A plus two towel backgrounds). Labels were drafted by the assistant and reviewed/approved by the owner.
- Trained **v3** on synthetic + real_v1 + real_v2. On 21 held-out real_v2 photos, v3 found 24/24 pads (reviewed-v2: 9/24, 0/12 Flexible 50A) with contact IoU 0.90 (reviewed-v2: 0.33). On the original 17-photo test it is about the same or slightly worse (recall 0.81 vs 0.83). [Full results and limits](docs/v3-results.md).
- v3 installs alongside reviewed-v2 in `weights/v3/`; demo confidence 0.75.
- Next: capture a fresh session on the final uniform background and keep part of it as an independent test.

## Surface damage stage (scratches/cracks) — 1 November 2026

[Stage 3 guide](docs/surface-damage.md): PatchCore anomaly detection on the predicted contact surface only, learned from undamaged pads. Stages 1–2 are unchanged. Build `weights/damage.pt`, then photograph scratched/cracked spare prints to set the threshold. The webcam demo and still-image JSON then show red heat and an OK/CHECK label per pad. Accuracy on real damaged pads has not been measured yet.

```bash
python scripts/build_damage_model.py --dataset /path/to/Gripper_real_v1_reviewed
python scripts/evaluate_damage.py --good data/damage/calib/good --damaged data/damage/calib/damaged --set-threshold
```

## Review phone field tests in the website

Inspection control now has a **Field tests** tab. Import the Android ZIP, review every original/overlay, add independent boxes and body/contact polygons (including cutouts), and export a separate results/label pack. Metrics use only checked references. Detector confidence comparisons preserve the original predictions and record checkpoint identity. [The 37-photo conveyor audit and review guide](docs/field-test-review.md) reports the frozen 0.75 baseline, two intact false alarms and the exploratory threshold trade-off.

## Android capture and field tests — 24 November 2026

[Install and use Gripper Capture](docs/android-capture.md). Version **0.4.0** adds a separate **Field test** tab for a fixed phone above the conveyor, with a default 50-photo target. It saves original 12 MP photos before analysis, runs detection, body/contact segmentation and PatchCore on the Mac, locks model/settings identity per session and exports every trial with JSON masks, overlays and separate human stage reviews. Offline/excluded trials remain preserved. No accuracy is inferred from predictions alone. The original 200-task development collection, native camera, torch and guides are retained.

For full field tests run `bash Start_field_test_server.command`, then pair its URL/token in the Android app. For detector-only collection use `bash Start_capture_server.command`. Android source is in `android/`. Version **0.4.2** adds checked pairing with HTTP/TLS guidance, picture-based design choices, generated specimen IDs and saved specimens that can be reused in any order. Its **Gripper Field Test** installer updates the 0.4.1 standalone app with the same package and signing certificate, preserving that app's storage. It also installs alongside the original Gripper Capture app; photos in that original app remain there. Build, signing and workflow checks pass; actual-phone checks remain pending. See the guide for regular and standalone builds. The [older 0.3 development APK](https://drive.google.com/file/d/1THzJzliFwSzzPimOhHGPzRYfBzCEQHBx/view) predates Field test. The guide explains setup, export validation and the actual-phone checks still required.

## Status — 29 October 2026

- Completed synthetic baseline: YOLO11n detection and U-Net body/contact segmentation.
- 100 real photos have assistant-drafted labels: 56 train, 14 validation, 17 test, 13 review-only.
- Provisional real baseline: 72.7% detection precision, 80.0% recall, 30.5% end-to-end contact IoU at confidence 0.25. Correct-box contact IoU is 74.9%.
- Mixed-data adaptation completed. On the same 17 real test images: detection precision 89.1%, recall 82.0%, end-to-end contact IoU 48.4% at confidence 0.25; still provisional against drafted labels.
- Laptop demo shows many false positives according to the owner; detection is the current priority.
- Live camera and stationary-photo JSON interfaces share the same project and chosen model pair. Camera-to-laser mapping is not implemented; an unvalidated surface-damage stage was added on 1 November 2026.

## Read first

- [Logbook](docs/FYP-logbook.md)
- [Training options and recommendation](docs/training-options.md)
- [Why masks look black](docs/mask-format.md)
- [Dataset location and preparation](data/README.md)
- [Validation results](docs/dataset_validation_v1.json)

The owner approved proceeding with a pretrained YOLO11n detector plus a ResNet-18-encoder U-Net. Both training stages, inference and full-resolution evaluation are implemented. Earlier tiny smoke-test checkpoints were development checks; completed baseline results are linked below.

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
- [Mixed-data Colab comparison](notebooks/compare_real_mixed.ipynb): adapts a copy of the completed synthetic baseline, then evaluates the same real test set. Mixed adaptation completed; real labels are now being prepared for owner review.

## Run the three-stage pipeline (webcam, JSON, HTTP API)

[Full guide](docs/inspection-api.md): detector → contact surface → PatchCore damage, shared by all three entry points.

```bash
python3 scripts/install_weights.py --run-dir runs/v3_20261103_215402_853144 --name v3 --damage runs/damage_20261104_005919/damage.pt --activate
bash Start_webcam.command                       # live; s saves JSON + pictures
python3 scripts/inspect_image.py --image photo.jpg --output outputs/photo.json
bash Start_inspection_server.command            # POST photos to http://127.0.0.1:8770/inspect
```

Image coordinates are pixels; scanner coordinates are explicitly uncalibrated.

## Review and correct the real labels

[Open the label-editor guide](docs/label-editor.md). Existing labels load automatically from your labelled dataset ZIP. Approve correct objects, or correct contact surfaces with closed polygons, movable vertices, brush/eraser, zoom/pan and undo. Edits save locally; export regenerates training masks and COCO annotations while preserving the split.

```bash
bash Start_label_editor.command
```

## Train with the manually corrected labels

[Reviewed-label training guide](docs/reviewed-training.md) · [New Colab notebook](notebooks/train_reviewed_colab.ipynb)

All 100 real photos are owner-approved. The next candidate uses clean synthetic starting weights, train-only real-photo reweighting and validation contact-Dice selection. It re-evaluates both earlier model pairs on the corrected test labels. This new training has not been executed by the assistant.


