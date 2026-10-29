# Training after manual label correction — 29 October 2026

Use `notebooks/train_reviewed_colab.ipynb` / `Train_reviewed_labels.ipynb` in Drive, with a T4 GPU and Run all. Inputs are already prepared in `MyDrive/FYP/inputs/`. The earlier notebook remains a record of the draft-label experiment.

## Checked input

- Uploaded archive: `Gripper_real_v1_reviewed.zip`, 70,670,507 bytes.
- SHA-256: `dad33f3dcae32cd9f990c0e525e91c23c7a054aab19d906adc9d1fb153c3c57d`.
- All 100 photos approved by the owner; 237 target fingertips, 41 hardware instances and 137 visible contact surfaces; 374 COCO annotations.
- Compared with the draft, target-body masks changed in 34 images and contact masks in 77. Original JPEG hashes are unchanged.
- Validation checks exact mask/COCO RLE equality, boxes/areas, IDs, containment, approval flags, original image hashes and layout-family allocation.
- The split stays 56 real train / 14 validation / 17 test / 13 review-only. Correcting the 13 review-only photos does not automatically promote them into training.

This is owner-reviewed annotation, not independent physical verification of contact or condition severity. The original `info.label_quality` text in the exported ZIP is conservative boilerplate; per-image approvals, object flags and the new validation report establish the current review state. The input archive is preserved byte-for-byte.

## New training configuration

The architecture stays YOLO11n plus two-output U-Net with a ResNet-18 encoder. Both initialise from the completed **synthetic-only** model pair, rather than resuming the model trained with incorrect real labels. This keeps a useful clean starting point; it does not erase the unavoidable limitations of the synthetic data.

Real training images receive four aliases each with their annotations and masks. This yields 480 synthetic + 224 real training exposures, from only **536 unique images**. Aliases enter training only; validation/test filenames, labels and sample counts remain unchanged. The ordinary random augmentations still operate per exposure. These duplicates are sampling weights, not independent samples or additional evidence.

Both stages use learning rate 0.00005, at most 50 epochs, and early-stopping patience 12. Batch sizes remain 8 for YOLO and 16 for U-Net. Detector input stays 768; segmentation crops stay 256. Avoid changing architecture/resolution and data labels all at once before this comparison.

YOLO's explicitly selected AdamW optimiser now has `warmup_bias_lr=0.0` so bias learning rates warm up from zero, rather than the general 0.1 default. See the [official training configuration](https://docs.ultralytics.com/modes/train/). This is a declared training change, not a claim that it caused any measured earlier errors.

U-Net still learns both body and contact channels; the best checkpoint and early stopping now follow **validation contact Dice** rather than the mean of body/contact Dice. Existing runs keep their old selection metric by default. Resuming with a different selection metric is rejected.

## Evaluation and operating threshold

All three checkpoint pairs are evaluated again on the **corrected** 17-image test split:

1. Original synthetic-only model.
2. Earlier mixed model trained using draft real annotations.
3. New reviewed-label candidate.

The common table uses confidence 0.25 and box-match IoU 0.5. Oracle crops diagnose segmentation with correct boxes; their detector precision/recall are not actual detector results. The corrected test contains 53 target instances, so the earlier 50-instance numbers cannot serve as the new comparison.

Before test evaluation, a confidence sweep on the 14 validation images selects maximum F0.5 (precision is weighted more strongly than recall). Its separately reported test operating point does not replace the common-threshold comparison. No test result chooses the threshold. With no all-negative validation scenes, this cannot establish reliability on arbitrary empty workbenches; representative new negative captures are still needed.

Label quality, real-data sampling, learning rate, epoch budget and checkpoint selection all change. Improved scores would support this training recipe; they would not isolate the effect of label correction alone. The test has already been inspected during development and shares capture sessions and specimens with training. Use a fresh capture-session test for final generalisation claims.

## Outputs and execution

A new `FYP/runs/reviewed_v2_<timestamp>/` folder receives model backups every five epochs, source archive, exact input hashes, validation/threshold reports, histories, corrected-label comparison CSV/JSON, per-model overlays and `READY.json` after full completion. Old runs and input ZIPs remain unchanged.

Typical full-budget estimate on the earlier T4: roughly **60–90 minutes**, including setup and repeated evaluation; early stopping can shorten it. This is an estimate, not a measured duration of this new experiment. The assistant prepared/checked the data and code; no GPU training was run in the CPU-only preparation environment.

A frozen training-source ZIP is a Colab input, not a second laptop demo project. The full maintained project remains on GitHub. New notebook source cells are syntax-checked. Three new preparation/counting tests, the complete reviewed-data validator, balanced dataset building and detector export were run locally. PyTorch training/inference checks run in the notebook after installing its pinned dependencies.
