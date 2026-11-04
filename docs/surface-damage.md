# Stage 3: contact-surface damage (scratches/cracks) — 1 November 2026

## What was chosen and why

**PatchCore** anomaly detection (Roth et al., *Towards Total Recall in Industrial Anomaly Detection*, CVPR 2022), run only on the contact surface found by stages 1–2.

| Option | Why not first |
| --- | --- |
| Pretrained crack/scratch detectors (DeepCrack, CrackForest, SDNET, NEU-DET, Severstal) | Trained on concrete, roads or rolled steel. 3D-print layer lines and Flexible 50A translucency look like defects to them; no checkpoint matches these pads. |
| Supervised YOLO/U-Net "scratch" class | Needs hundreds of labelled damaged surfaces. There are none yet. Worth comparing later. |
| Zero-shot CLIP anomaly methods (WinCLIP, AnomalyCLIP) | No training, but clearly less accurate than PatchCore on the MVTec AD benchmark. |
| **PatchCore** | Learns from **undamaged** surfaces only; ~99% image AUROC on MVTec AD in the paper; builds in minutes without gradient training; gives a heatmap for later laser targeting. |

EfficientAD is the main faster alternative if PatchCore is too slow on the Mac.

Implementation: `src/gripper_cv/anomaly.py`. It follows the paper (Wide-ResNet-50 layer2+layer3 ImageNet features, 3×3 local averaging, greedy coreset memory bank at 10%, nearest-neighbour patch distance, maximum patch score per surface). Project-specific changes:

- **Masked:** only feature cells inside the contact mask, eroded by one cell (8 px at 256 px crop), are stored or scored. Background, hardware and the pad outline cannot raise the score.
- **Rotations:** each good crop is stored at 0/90/180/270°, because pads lie at any in-plane angle.
- No anomalib dependency: avoids its extra packages and lets the contact mask be applied.

## Does the pipeline hurt accuracy?

- Stages 1–2 are unchanged and their outputs are only read. Their measured detection and contact results stay valid.
- Stage 3 inherits their errors. A missed pad is never checked; a false box is checked on the wrong object. A wrong contact mask scores the wrong area. Report stage-3 results on photos where the pad was found, and **separately** list photos where no surface was scored.
- Cropping to the contact surface removes most sources of false alarms. Running a damage model on the full frame would be worse.
- Cost: roughly one extra backbone pass per pad. Measure the time on the Mac; it is printed in the demo.
- A laptop webcam may not resolve hairline cracks. Enlarging a small crop to 256 px adds no detail. Use 12 MP phone stills for measured results.

## 1. Build the model from undamaged pads

From the reviewed real exports (labelled contact masks, train + val photos; every test split excluded). `--dataset` can be repeated:

```bash
python scripts/build_damage_model.py --dataset data/real_v1_reviewed --dataset data/real_v2_reviewed --output weights/damage.pt
```

**Easiest: Colab.** `notebooks/build_damage_colab.ipynb` builds the model from both reviewed ZIPs on a GPU, then runs a false-alarm check on all held-out undamaged test pads (`scripts/score_good_surfaces.py`). Copy the resulting `damage.pt` into `weights/`.

The webcam sees surfaces differently from the phone. Add webcam frames of **undamaged** pads too (contact surfaces come from your detector + U-Net, so check the overlays first):

```bash
python scripts/inspect_image.py --camera 0 --output outputs/good_webcam/inspection.json --no-damage
python scripts/build_damage_model.py --dataset /path/to/Gripper_real_v1_reviewed --images outputs/good_webcam --output weights/damage.pt --replace
```

Each Space press saves one frame. `*_overlay.jpg` previews are skipped automatically; delete any capture whose pad or contact surface was wrong before building.

Materials look very different. If Flexible 50A or resin surfaces are flagged while undamaged, build one model per material and pass the matching one, for example `--material flex50A --output weights/damage_flex50A.pt`.

The first build downloads the ImageNet Wide-ResNet-50 weights (about 130 MB) once. `--backbone resnet18` is faster but usually less accurate.

**Provisional threshold:** 20% of the photos are kept out of the memory bank. The highest score among those undamaged held-out surfaces becomes the starting threshold. It has seen no damage and is only a starting point.

## 2. Photograph damaged prints and set the threshold

Scratch or crack a few spare prints on the contact face. Record what you did to each, for example "PLA P03, 10 mm scratch with a craft knife".

- Put **one pad per photo**.
- Put undamaged pads in `data/damage/calib/good/` and damaged pads in `data/damage/calib/damaged/`.
- Include all three materials.
- Use the same camera, distance and lighting you will demonstrate with.

```bash
python scripts/evaluate_damage.py --good data/damage/calib/good --damaged data/damage/calib/damaged --set-threshold --max-false-alarm-rate 0.05
```

This picks the lowest threshold that keeps false alarms on good photos within 5%. It saves the threshold in the model and writes overlays plus `summary.json` (AUROC, caught/missed, false alarms) to `outputs/damage_eval/`.

## 3. Report it honestly

Numbers from the photos used to choose the threshold are optimistic. Capture a **separate session** of good and damaged pads, then run without `--set-threshold`:

```bash
python scripts/evaluate_damage.py --good data/damage/test/good --damaged data/damage/test/damaged --output outputs/damage_test
```

Report AUROC, recall and false-alarm rate at the frozen threshold, plus the number of photos where no surface was scored.

## 4. Webcam and JSON

`weights/damage.pt` is loaded automatically when it exists:

```bash
bash Start_webcam.command --conf 0.5
```

- Red heat marks surface areas unlike the stored undamaged ones.
- The label under each box reads `surface OK 0.62` or `CHECK surface 1.40`. The value is the score divided by the threshold, so 1.0 means at the threshold.
- Press **x** to switch the damage stage on or off.
- Use `--damage-model weights/damage_flex50A.pt` to choose a material model, or `--no-damage` to skip it.

`inspect_image.py` adds `surface_damage` to each object. It contains:

- the score, threshold and normalised score;
- the status: `flagged`, `within_normal`, `no_threshold` or `not_scored`;
- the heatmap peak position in image pixels;
- the region above the threshold, when one exists, as exact RLE and contours.

## Limits

- The score measures difference from the stored good surfaces, not "crack" specifically. Dust, glare, a fingerprint or a new material can also be flagged.
- It is not a probability or a severity measure. Severity needs the planned laser measurements and functional tests.
- Development checks in the assistant environment used a randomly initialised backbone on synthetic textures. They check the code paths only, not accuracy. Pretrained-weight results on real pads still have to be measured on the Mac.
