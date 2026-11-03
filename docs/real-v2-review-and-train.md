# Review batch 2 and run the v3 training

## 1. Review the drafted labels

```bash
bash Start_label_editor.command --dataset data/real_v2
```

Edits save to `data/real_v2_review_edits/`, separate from the real_v1 edits. 71 of 98 photos show a yellow warning. Most say "contact face approximated", which means the old U-Net failed, so the contact face is just the body mask shrunk slightly. Check that face carefully, especially on V-groove pads, the holed P08 pads and the L-shaped P07/P10 pads, where the mounting flange is not a contact face. Body masks and object counts were checked visually and are usually right.

Other things to check:
- Negative scenes T047, T095, T045, T096, T097 and T046 contain a non-target part labelled as **hardware** (purple). Confirm none of them is actually a pad.
- T040: the item tagged *Grey resin P09* looks white in the photo. Check the material tag.

Then press **Export dataset**. It downloads `Gripper_real_v2_reviewed.zip`.

## 2. Colab

Upload to `My Drive/FYP/inputs/`:
- `Gripper_real_v2_reviewed.zip` (from the editor)
- `data/Gripper_CV_v3_training_code.zip` (includes the current reviewed-v2 weights)
- `Gripper_real_v1_reviewed.zip` and `Gripper_dataset_v1_600_images.zip` (already there)

Open `notebooks/train_v3_colab.ipynb`, select a T4 GPU and run all. It trains on synthetic + real_v1 train + real_v2 train, selects on the 14 real_v1 validation photos, and compares the synthetic baseline, the previous mixed model, reviewed-v2 and v3 on **test_real** (17) and **test_real_v2** (21).
