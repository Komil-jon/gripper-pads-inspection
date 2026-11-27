# Model versions and the comparison plan

## Versions available (25 November 2026)

Four versions are reported. A fifth model trained in between ("first mixed", run mixed_20261029_001128_246106) is excluded: it was trained on unreviewed draft labels, so its results would not be valid evidence.


| Version | Trained on | Detector SHA-256 | U-Net SHA-256 | Local folder |
| --- | --- | --- | --- | --- |
| Synthetic baseline (run 20261028_184429_507931) | 480 synthetic | `b25a8f51…fcad62` | `b8ac1dc4…a2a` (portable re-save of `b7b0f1e0…a73d`, epoch 62) | `weights/synthetic_baseline` |
| Reviewed-v2 (reviewed_v2_20261029_170110_204609) | synthetic + 56 real (owner-reviewed) | `37705989…d75d` | `36987b9b…34b2` | `weights/reviewed_v2` |
| v3 (v3_20261103_215402_853144) | synthetic + 56 + 77 real | `f4f8fe6d…007f` | `7c2f70bf…5290` | `weights/v3` |
| **v4** (v4_20261125_211111_521623, live in Studio) | synthetic + 56 + 77 + 78 real | `84563316…1b5536` | `cdbb648e…27c6` | `weights/v4` |
| PatchCore damage model (damage_20261104_005919) | 129 undamaged contact faces, real v1 + v2 | — | — | `weights/v3/damage.pt` (`47a530dd…f5ed`) |

Weights are in the repository (`weights/<version>/`); the hashes above identify them. The baseline detector hash matches the starting-model hash recorded in the v3 run; its U-Net was re-saved once to remove a Python-version-specific path object, with the weights unchanged.

## v4 training run (25 November 2026)

Colab T4, run `v4_20261125_211111_521623`, bundle SHA-256 `62b9ef7c…eda0e`, results ZIP `d8686f43…07a0`; record in `runs/v4_20261125_211111_521623/`. Same recipe as v3 (starts from the synthetic baseline, learning rate 5e-5, real photos repeated 4×, at most 50 epochs, patience 12, detector input 768). 211 unique real training photos; validation 23 real photos (14 batch 1 + 9 station). Early stopping ended the detector at epoch 38 and the U-Net at epoch 29.

- Detector confidence chosen on validation only: **0.75** (maximum F0.5), precision 1.000, recall 0.862 (25 / 0 / 4).
- U-Net, best validation epoch: contact Dice 0.942, IoU 0.891.
- On the hand-held test sets (never trained on), v4 matches v3: batch 1 at 0.75 precision 0.971 / recall 0.623 (v3 0.969 / 0.585); batch 2 at 0.75 precision 1.000 / recall 1.000, contact IoU 0.899 (v3 0.895). Full table: `results/model_comparison/COMPARISON.md`. The 19 earlier station photos are in v4's training data, so v4 is not scored on them; the 26 November session is its station test ([station-session-2026-11-26.md](station-session-2026-11-26.md)).

## What each version was trained on (for the report)

Stages 1–2 (detector = YOLO11n, COCO-pretrained; contact segmenter = U-Net with an ImageNet ResNet-18 encoder):

| # | Version | Starts from | Training photos | Labels | Selection (validation) |
| --- | --- | --- | --- | --- | --- |
| 1 | Synthetic baseline | pretrained YOLO11n / ResNet-18 | 480 rendered scenes | generated, exact | 60 synthetic |
| 2 | Reviewed-v2 | the synthetic baseline (fresh fine-tune) | 480 rendered + 56 real batch 1 (repeated 4×) | real labels **owner-reviewed** | 14 real batch 1 |
| 3 | v3 (current) | the synthetic baseline (fresh fine-tune) | 480 rendered + 56 batch 1 + 77 batch 2 (repeated 4×) | owner-reviewed | 14 real batch 1 |
| 4 | v4 | the synthetic baseline, same recipe as v3 | 480 rendered + 56 + 77 + **78 conveyor-station photos** (repeated 4×) | owner-reviewed | 14 batch 1 + 9 station |

Real batch 1: 100 hand-held phone photos on cloth backgrounds (28–29 Oct). Batch 2: 98 guided phone photos, two towel backgrounds, more Flexible 50A (1–3 Nov). Batch 3: the 24 Nov conveyor sessions at 43 and 35 cm, including 12 non-target photos. Each step adds one thing: 1 → 2 adds real photos with reviewed labels, 2 → 3 a second real batch, 3 → 4 the conveyor station.

Stage 3 (PatchCore: Wide-ResNet-50 features, memory bank of undamaged contact faces only, 10% coreset, threshold = highest score on the 20% of faces held out, seed 0). Each version's memory bank uses the data that version's stages 1–2 were trained with:

| # | Version | Memory bank | Threshold | File |
| --- | --- | --- | ---: | --- |
| 1 | Synthetic baseline | 506 rendered contact faces (synthetic train + validation) | 2.961 | `weights/synthetic_baseline/damage.pt` |
| 2 | Reviewed-v2 | 62 undamaged faces, real batch 1 train + validation | 2.815 | `weights/reviewed_v2/damage.pt` |
| 3 | v3 | 129 undamaged faces, batches 1–2 train + validation (built 4 Nov) | 2.868 | `weights/v3/damage.pt` |
| 4 | v4 | 179 undamaged faces, batches 1–3 train + validation; the 3 scratched pads excluded | 2.858 | `weights/patchcore_v2/damage.pt` |

Stage-3-only comparison on surfaces no memory bank saw: `results/patchcore_comparison/COMPARISON.md`. Intact false alarms on 52 hand-held test faces: 12, 17, 1, 1 (versions 1–4). Batch 2 brought translucent Flexible 50A into the bank, which removed most false alarms; the batch-1-only bank flags every Flexible 50A face. Scratched pads flagged: 0, 2, 2, 0 of 3. Version 4 lowers all scores (its bank holds these same pads intact), so its single all-material threshold misses the scratches; see below.

## Results that already exist (same test photos for every version)

From `runs/v3_20261103_215402_853144/comparison_v3.csv`, detected boxes, confidence 0.25:

| Test set | Version | Precision | Recall | Body IoU | Contact IoU |
| --- | --- | ---: | ---: | ---: | ---: |
| test_real (17 photos) | Synthetic baseline | 0.745 | 0.774 | 0.501 | 0.353 |
| | Reviewed-v2 | 0.917 | 0.830 | 0.631 | 0.601 |
| | v3 | 0.915 | 0.811 | 0.578 | 0.526 |
| test_real_v2 (21 photos) | Synthetic baseline | 0.923 | 0.500 | 0.477 | 0.505 |
| | Reviewed-v2 | 0.900 | 0.375 | 0.302 | 0.330 |
| | v3 | 0.923 | 1.000 | 0.960 | 0.895 |

## Comparison to run after batch 3 is labelled

1. Every available version, the same pipeline settings, on **test_real**, **test_real_v2** and the new **test_real_v3** (19 station photos, 8 held-out pads, 2 non-target photos): precision, recall, body/contact IoU with detected boxes, and contact IoU with reference boxes (segmentation quality on its own).
2. Train **v4** on synthetic + real batches 1–3 training splits (batch 3: 59 photos), choosing the confidence on the validation splits only, then add it to the same table.
3. **PatchCore v2**: rebuild the memory bank with the undamaged batch 3 training contact faces (excluding damaged pads and every test image), then compare intact false alarms and the damaged pads in test against the current model at the stored threshold.

Different test sets measure different things: test_real and test_real_v2 are hand-held photos on cloth backgrounds; test_real_v3 is the conveyor station. No single number should be pooled across them.

## PatchCore v1 vs v2 on the three scratched pads (never in either memory bank)

Reviewed contact masks, 1536 × 2048 photos, each version's own stored threshold:

| Pad | v1 score | v2 score |
| --- | ---: | ---: |
| Flexible 80A v2 P01, scratched | 2.94 (flagged) | 2.74 |
| P02, scratched | 2.95 (flagged) | 2.73 |
| P03, scratched | 2.59 | 2.33 |
| Same three pads intact (43 cm; in the v2 memory bank) | 2.39–2.47 | 1.62–1.79 |

v2 lowers every score because it has learned the station's appearance, including these pads intact. The gap between scratched and intact grows (about 0.9 versus 0.2–0.5), but the single all-material threshold, set by the noisiest undamaged faces (translucent Flexible 50A), now sits above the scratches. The intact scores of the same pads are in-sample for v2 and only illustrate the gap. The likely remedy is a per-material threshold, which needs scratched examples of each material for calibration and a separate session to test it. Later the same day v4 was given an operating threshold of 2.72 (90th percentile of its held-out undamaged scores), which flags P01 and P02; that choice is tested on the 26 November session.

## v4 PatchCore at 256 versus 512 pixel crops

Same memory-bank data (179 undamaged faces, scratched pads excluded), same 52 unseen intact hand-held faces and 3 scratched pads. The 512 model was built from all 658,624 patches before the 10% coreset (no random cap). Scores and thresholds: `results/patchcore_comparison/v4_256_vs_512.json`.

| Crop | Memory patches | Threshold rule | Threshold | Intact false alarms | Scratched flagged (1536 photo / 12 MP original) | AUROC (1536 / 12 MP, exploratory) |
| --- | ---: | --- | ---: | --- | --- | --- |
| 256 | 13,739 | max held-out | 2.858 | 1/52 | 0/3 / 0/3 | 0.71 / 0.75 |
| 256 | | 90th pct held-out (installed) | 2.719 | 8/52 | 2/3 / 2/3 | |
| 512 | 65,862 | max held-out | 2.978 | 1/52 | 0/3 / 0/3 | 0.74 / 0.78 |
| 512 | | 90th pct held-out | 2.829 | 4/52 | 0/3 / 1/3 | |

Scratched scores at 256: 2.74, 2.73, 2.33; at 512: 2.65, 2.77, 2.53. The higher resolution lifts the faint P03 scratch (2.33 → 2.53) but also widens the spread of intact scores (maximum 2.87 → 3.14), so its thresholds rise with it and it catches fewer scratched pads at either rule. With three scratched pads the AUROC difference means nothing. The 256 model stays installed because it misses fewer damaged pads; the 512 file (208 MB, too large for the repository) is kept locally in `weights/v4_patchcore512/` for the station session, where scratched pads of several materials can settle the choice.

## Anomaly score by material, every version, 35 cm station session

![Anomaly score by material for each version](../results/patchcore_comparison/score_by_material_all_versions.png)

The 37 trusted contact faces of the 35 cm session (34 intact, 3 scratched Flexible 80A v2), the same masks for every version (v3 pipeline, input 768), so only the memory bank differs. Each panel shows that version's threshold (v4: the 2.72 operating point) and the recall-first threshold (the highest that still flags every scratched pad). Hollow points were in that version's memory bank and are in-sample. Only v4 has batch 3 in its bank, so 32 of its 34 intact points are in-sample and its low intact scores are not evidence. Scores: `results/patchcore_comparison/scores_35cm_all_versions.json` (`scripts/score_35cm_all_versions.py`, then `scripts/plot_patchcore_by_material.py`).

| Version | Threshold | Unseen intact flagged | Scratched flagged (scores) |
| --- | ---: | --- | --- |
| Synthetic baseline | 2.96 | 8/34 (every Flexible 50A face) | 0/3 (2.84, 2.92, 2.67) |
| Reviewed-v2 | 2.81 | 11/34 | 2/3 (3.14, 3.03, 2.80) |
| v3 | 2.87 | 3/34 | 2/3 (2.89, 2.96, 2.69) |
| v4 | 2.72 | 0/2 | 2/3 (2.74, 2.78, 2.36) |

## All four versions on a new station session (26 November 2026)

26 new photos at the station (22 pads, an empty belt, three non-pad objects, two unnamed), confidence 0.75: v4 found 21/22 pads with no false boxes, v3 20, the synthetic baseline 19 (two boxes on station hardware), reviewed-v2 17. Scratched pads flagged: v3 3/3, v4 2/3; all false alarms were on translucent Flexible 50A. Full table: `results/cv_versions_2026-11-26/SUMMARY.md`.

Scored against the owner-reviewed labels (27 November; `results/cv_versions_2026-11-26/scored/SCORED.md`), confidence 0.75:

| Version | Precision | Recall | Body IoU | Contact IoU | Contact IoU, reference boxes |
| --- | ---: | ---: | ---: | ---: | ---: |
| Synthetic baseline | 0.773 | 0.773 | 0.690 | 0.667 | 0.726 |
| Reviewed-v2 | 0.944 | 0.773 | 0.661 | 0.663 | 0.709 |
| v3 | 1.000 | 0.909 | 0.892 | 0.817 | 0.899 |
| v4 | 1.000 | 0.955 | 0.925 | 0.883 | 0.942 |

Every missed pad is translucent Flexible 50A; with reference boxes its contact IoU is 0.15, 0.01, 0.77 and 0.90 for versions 1–4, while the other materials are 0.89 or more for every version. The labels were drafted from v4's outlines, so v4's IoU may be favoured.
