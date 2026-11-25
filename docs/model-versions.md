# Model versions and the comparison plan

## Versions available (25 November 2026)

| Version | Trained on | Detector SHA-256 | U-Net SHA-256 | Local folder |
| --- | --- | --- | --- | --- |
| Synthetic baseline (run 20261028_184429_507931) | 480 synthetic | `b25a8f51…fcad62` | `b8ac1dc4…a2a` (portable re-save of `b7b0f1e0…a73d`, epoch 62) | `weights/synthetic_baseline` |
| First mixed model (mixed_20261029_001128_246106) | synthetic + 56 real (draft labels) | `924ec1a5…99d7` | `afbfa89d…3bee` | `weights/first_mixed` (downloaded from Drive `FYP/runs/mixed_20261029_001128_246106`, fingerprints match the v3 run record) |
| Reviewed-v2 (reviewed_v2_20261029_170110_204609) | synthetic + 56 real (owner-reviewed) | `37705989…d75d` | `36987b9b…34b2` | `weights/reviewed_v2` |
| **v3** (v3_20261103_215402_853144, current) | synthetic + 56 + 77 real | `f4f8fe6d…007f` | `7c2f70bf…5290` | `weights/v3` |
| PatchCore damage model (damage_20261104_005919) | 129 undamaged contact faces, real v1 + v2 | — | — | `weights/v3/damage.pt` (`47a530dd…f5ed`) |

Weights are kept local (not in Git); the hashes above identify them. The baseline detector hash matches the starting-model hash recorded in the v3 run; its U-Net was re-saved once to remove a Python-version-specific path object, with the weights unchanged.

## What each version was trained on (for the report)

Stages 1–2 (detector = YOLO11n, COCO-pretrained; contact segmenter = U-Net with an ImageNet ResNet-18 encoder):

| # | Version | Starts from | Training photos | Labels | Selection (validation) |
| --- | --- | --- | --- | --- | --- |
| 1 | Synthetic baseline | pretrained YOLO11n / ResNet-18 | 480 rendered scenes | generated, exact | 60 synthetic |
| 2 | First mixed | the synthetic baseline (30-epoch adaptation) | 480 rendered + 56 real batch 1 | real labels were **drafts** (not reviewed) | 14 real batch 1 |
| 3 | Reviewed-v2 | the synthetic baseline (fresh fine-tune) | 480 rendered + 56 real batch 1 (repeated 4×) | real labels **owner-reviewed** | 14 real batch 1 |
| 4 | v3 (current) | the synthetic baseline (fresh fine-tune) | 480 rendered + 56 batch 1 + 77 batch 2 (repeated 4×) | owner-reviewed | 14 real batch 1 |
| 5 | v4 (to train) | the synthetic baseline, same recipe as v3 | 480 rendered + 56 + 77 + **78 conveyor-station photos** (repeated 4×) | owner-reviewed | 14 batch 1 + 9 station |

Real batch 1: 100 hand-held phone photos on cloth backgrounds (28–29 Oct). Batch 2: 98 guided phone photos, two towel backgrounds, more Flexible 50A (1–3 Nov). Batch 3: the 24 Nov conveyor sessions at 43 and 35 cm, including 12 non-target photos. Changing only one thing at a time is the point: 2 → 3 isolates label review, 3 → 4 adds a second real batch, 4 → 5 adds the station domain.

Stage 3 (PatchCore, Wide-ResNet-50 features, memory bank of undamaged contact faces only):

| Version | Memory bank | Threshold |
| --- | --- | --- |
| PatchCore v1 (damage_20261104) | 129 undamaged contact faces from 82 real batch 1 + 2 training/validation photos | highest score on 34 held-out undamaged faces (2.868) |
| PatchCore v2 (built 25 Nov, `weights/patchcore_v2/damage.pt`, SHA-256 `51bd964661a10503040b49fce45a4e612cb2c8d04ee0632dbe90f531914908c2`) | 179 undamaged faces from 138 batch 1–3 training/validation photos (13,739 patches); the 3 scratched Flexible 80A v2 photos excluded automatically | highest score on 55 held-out undamaged faces (2.858) |

## Results that already exist (same test photos for every version)

From `runs/v3_20261103_215402_853144/comparison_v3.csv`, detected boxes, confidence 0.25:

| Test set | Version | Precision | Recall | Body IoU | Contact IoU |
| --- | --- | ---: | ---: | ---: | ---: |
| test_real (17 photos) | Synthetic baseline | 0.745 | 0.774 | 0.501 | 0.353 |
| | First mixed | 0.913 | 0.792 | 0.603 | 0.492 |
| | Reviewed-v2 | 0.917 | 0.830 | 0.631 | 0.601 |
| | v3 | 0.915 | 0.811 | 0.578 | 0.526 |
| test_real_v2 (21 photos) | Synthetic baseline | 0.923 | 0.500 | 0.477 | 0.505 |
| | First mixed | 0.667 | 0.333 | 0.297 | 0.327 |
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

v2 lowers every score because it has learned the station's appearance, including these pads intact. The gap between scratched and intact grows (about 0.9 versus 0.2–0.5), but the single all-material threshold, set by the noisiest undamaged faces (translucent Flexible 50A), now sits above the scratches. The intact scores of the same pads are in-sample for v2 and only illustrate the gap. The likely remedy is a per-material threshold, which needs scratched examples of each material for calibration and a separate session to test it. Until then v1 stays the station default.
