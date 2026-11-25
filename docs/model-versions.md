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
