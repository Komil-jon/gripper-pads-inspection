# Real batch 3 (conveyor station) — data, labelling and split

## Data status (25 November 2026)

| Set | Images | Where | Status |
| --- | ---: | --- | --- |
| Synthetic | 600 | `data/synthetic_v1` | In Git, validated (1,648 annotations) |
| Real batch 1 | 100 | `data/real_v1_reviewed` | In Git, owner-reviewed, validated (374 annotations) |
| Real batch 2 | 98 | `data/real_v2_reviewed` | In Git, owner-reviewed, validated (221 annotations) |
| **Real batch 3** | **87** | `data/real_v3` | **Drafts ready for owner review** |

`python scripts/validate_datasets.py` re-checks every image hash, mask and COCO record of the first three sets.

Batch 3 is both conveyor field sessions of 24 November 2026: 37 photos at about 43 cm and 50 photos at 35 cm (phone fixed above the belt, torch on). They contain **75 pad photos of 36 physical specimens** (each specimen appears at both heights; PLA P01–P03 twice at 35 cm) and **12 non-target photos**: 10 station parts/other objects, plus the curved perforated part registered as grey resin P10 in both sessions, which is not a target design. Flexible 80A v2 P01–P03 were scratched before the 35 cm session; at 43 cm they were intact. Every image carries its batch, trial, specimen, material, condition, camera height and the SHA-256 of the untouched original (originals in `data/field_tests/2026-11-24_{43cm,35cm}_raw/`, manifests beside them).

Images are prepared exactly like batch 2: upright, resized from 3000 × 4000 to 1536 × 2048.

## Draft labels

`scripts/build_real_v3.py` makes one draft per pad from two independent sources and states which was used in each image's note:

- **72** model drafts (the current detector + U-Net at input 1280) that agree with a classical threshold draft (body IoU ≥ 0.5), or where the classical draft was implausible;
- **3** classical body drafts whose contact face is only the shrunk body (b43 t24, t31, t34): **redraw these contact faces**;
- **12** non-target photos with no objects.

Translucent Flexible 50A contact faces in the model drafts are often fragmented. Expect to redraw most of them.

## Labelling

```bash
bash Start_label_editor.command --dataset data/real_v3
```

Opens <http://127.0.0.1:8765>; edits autosave to `data/real_v3_review_edits/`. For each image: fix the **object body** (whole pad including visible side walls), then **Clear surface** and trace the **visible contact face only** (no flanges or side walls; leave empty if hidden). Tick the pad, then **Approve image & next**. Non-target photos: check that nothing is labelled (or mark a visible station part as *Related hardware / distractor*), then approve. When all 87 are approved, **Export dataset** gives `Gripper_real_v3_reviewed.zip`.

## Split (agreed and frozen 25 November 2026)

`scripts/split_real_v3.py` (seed 20261125) wrote `data/real_v3_splits/{train_real,val_real_v3,test_real_v3}.txt` and `data/manifests/real_v3_split.json` before any training on batch 3. The dataset folder itself is untouched (the label editor fingerprints it); the split is applied when the reviewed export is prepared for training.

| Split | Photos | Pad photos | Pads | Non-target photos |
| --- | ---: | ---: | ---: | ---: |
| Train | 59 | 50 | 24 | 9 |
| Validation | 9 | 8 | 4 (PLA P05, resin P02, Flex80 P06, Flex50 P07) | 1 (grey holed plate) |
| Test | 19 | 17 | 8: PLA P02, P04; resin P03, P06; Flex80 P01 (scratched at 35 cm), P05; Flex50 P09, P10 | 2 (white bracket, small grey part) |

The 8 test pads are 8 different designs. Non-target photos were grouped by object, with look-alike parts kept together (small white block 41/48; grey bent parts 46/47/50; the perforated part in both sessions).

## Split: reasoning

### Why not a random photo split

Each physical pad appears in 2–3 photos (two heights, repeats). A photo-level random split puts the same pad in training and test, so the test would partly measure memorisation of that pad's print texture, translucency and flash. The split unit must be the **physical specimen**: all photos of one pad go to the same split. The 12 non-target photos are grouped by object (the perforated part appears in both sessions and stays in one split).

### Proposed rule

- Group by physical specimen; stratify by material so every material appears in each split.
- **Test: 2 specimens per material (8 specimens, about 17 pad photos) + 3 non-target groups. Validation: 1 specimen per material (4 specimens, about 8 photos) + 2 non-target groups. Train: the remaining 24 specimens (about 50 photos) + 6 non-target groups.**
- Within a material, the two test specimens must be different pad designs, so the test covers several geometries. Selection by a recorded random seed under that constraint, written to `test_real_v3.txt` / `val_real_v3.txt` / `train_real.txt` **before** any training or result is seen. Never changed afterwards.
- The damaged Flexible 80A v2 pads stay with their specimen group in either session.
- Batches 1 and 2 and the synthetic set keep their existing frozen splits, so earlier results stay comparable.

### Why these sizes

About 25% of specimens for testing is a trade-off. Every test specimen is one fewer training specimen in the station domain, but the test estimate needs enough photos to mean something. With 19 test photos and a true recall around 95%, the 95% Wilson interval is about 0.75–0.99; with 10 photos it is about 0.72–1.00. Below about 15 photos the interval barely shrinks, so a smaller test would waste the data. A larger one would remove too many of the 36 specimens from training. Validation (4 specimens) is used only to choose the confidence threshold and stop training, never to report results.

### Stronger option if time allows

Specimen-grouped 5-fold cross-validation: train five times, each time holding out a different fifth of the specimens, so every specimen is tested once. This roughly quadruples the number of test photos behind each reported number, at the cost of five training runs.

### What the existing splits mean (for the report table)

- **Synthetic 480 / 60 / 60:** generated scenes, split by scene (80/10/10). Synthetic test is a sanity check of the pipeline, not real-world accuracy.
- **Batch 1 56 / 14 / 17 / 13:** split by manually assigned layout families, so no near-identical layout crosses splits. 13 difficult images were held back as "review only" because their labels were uncertain; they are neither trained on nor scored.
- **Batch 2 77 / 0 / 21:** 20% test chosen at random per material (seed 20261103), at photo level. Batch 2 shares its session and physical pads with its training photos, so its test is a development check, which the results already state.

### Limit that no split of these photos removes

The field photos use the same printed pads as the earlier batches. A batch 3 test therefore measures generalisation to the **station setting** (conveyor background, camera heights, lighting), not to **pads the model has never seen**. That needs a fresh session with prints never photographed before, for example the textured pair and the five additional fingertips in `hardware/gripper_specimens/`, kept untouched as the final independent test.
