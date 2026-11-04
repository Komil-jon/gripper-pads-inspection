# v3 training results — 3 November 2026

Run `v3_20261103_215402_853144` (Colab T4, notebook `notebooks/train_v3_colab.ipynb`). Raw outputs are in `results/v3/`.

## What was trained

- **Training:** 480 synthetic + 56 real_v1 + 77 real_v2 photos. The 133 real photos are repeated 4× as sampling weight, giving 1,012 training entries.
- **Selection:** the U-Net checkpoint (contact Dice) and the detector confidence (F0.5 → **0.75**) were chosen on the 14 real_v1 validation photos only.
- **Never trained on:** `test_real` (17 real_v1 photos) and `test_real_v2` (21 real_v2 photos, 24 pads, 2 empty scenes).
- Both models start from the synthetic-only checkpoints. The detector stopped at epoch 36 (best 24) and the U-Net at epoch 26.

## Results (confidence 0.25, box IoU 0.5)

### test_real_v2 — new batch (Flexible 50A, new towels)

| Model | Precision | Recall | FP | Missed | Body IoU | Contact IoU |
|---|---|---|---|---|---|---|
| synthetic baseline | 0.923 | 0.500 | 1 | 12 | 0.48 | 0.51 |
| previous mixed | 0.667 | 0.333 | 4 | 16 | 0.30 | 0.33 |
| reviewed-v2 | 0.900 | 0.375 | 1 | 15 | 0.30 | 0.33 |
| **v3** | **0.923** | **1.000** | 2 | **0** | **0.96** | **0.90** |

At the validation-selected confidence of 0.75, v3 found 24/24 pads with 0 false detections. Reviewed-v2 found 0 of 12 Flexible 50A pads; v3 found all 12. With oracle boxes, reviewed-v2's body IoU on this set was only about 0.50, so the old U-Net also failed on the new materials.

### test_real — original 17 photos

| Model | Precision | Recall | FP | Missed | Contact IoU | Contact IoU (oracle boxes) |
|---|---|---|---|---|---|---|
| reviewed-v2 | 0.917 | 0.830 | 4 | 9 | 0.60 | 0.91 |
| v3 | 0.915 | 0.811 | 4 | 10 | 0.53 | 0.89 |

v3 is slightly worse here: one more missed pad and lower end-to-end contact IoU. That is small on 17 photos, but should be reported.

## Limits

- `test_real_v2` shares a session, backgrounds and physical specimens with the real_v2 training photos. It shows the model learned the new materials, not that it generalises to new setups.
- real_v2 contact labels began as assistant approximations (78/118 pads) and were then reviewed by the owner.
- Several factors changed together (more data, new materials, new backgrounds), so this is not an ablation.
- The final inspection background has not been tested. Next step: a fresh capture session on the chosen uniform background (B3/B4), kept partly as an independent final test.

## Use v3 in the webcam demo

```bash
python scripts/install_weights.py --run-dir /path/to/v3_20261103_215402_853144 --name v3
bash Start_webcam.command --model-dir weights/v3 --conf 0.75
```

`weights/detector.pt` / `weights/unet.pt` (reviewed-v2) stay as the default.

![v3 demo overlay](v3-demo-overlay.jpg)
