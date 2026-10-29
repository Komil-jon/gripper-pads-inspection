# Real data and adaptation experiment

100 photographs captured on 28 October 2026 were prepared upright at 1536 × 2048. SHA-256 mappings to the untouched original ZIP are retained. There are no exact duplicate originals/prepared images; this does not prove statistical independence.

Annotations are **AI-assisted drafts**, built from assistant-selected instance boxes, prompted MobileSAM masks and assistant-drawn visible-contact polygons. They are not independently human-audited ground truth. Source/overlay review is provided for all 100 photos. Body contours and contact boundaries can be imperfect; use the review viewer to flag corrections before reporting research accuracy.

- 273 visible components: 232 target fingertip instances and 41 out-of-scope hardware instances.
- Target body and contact labels are separate overlapping channels with shared instance IDs. Only the visible contact face is labelled; hidden surfaces are empty.
- 56 real training images; 14 real validation; 17 real test; 13 review-only.
- Review-only images are 0004, 0006, 0026, 0043, 0044, 0046, 0053, 0060, 0087, 0088, 0090, 0095, 0096. Reasons include overlapping silhouettes, very small white objects, low light and edge-on faces. These are retained but not trained/scored.
- Splits use manually assigned conservative layout families. No eligible family crosses train/validation/test. Physical specimens, session and backgrounds recur; this does not establish generalisation to unseen specimens, printing materials or labs.

The mixed archive includes all 600 synthetic and 100 real images. Only **480 synthetic + 56 real = 536** enter training. The original synthetic validation/test splits remain separate. The real validation split selects adapted checkpoints; the same 17 real test photos compare baseline and adapted models. Review-only labels are never fed into training or scored evaluation by default.

`notebooks/compare_real_mixed.ipynb` uses the completed synthetic run, copies its checkpoints and fine-tunes for up to 30 epochs per stage at learning rate 0.0001. Original weights are preserved. This tests practical adaptation, not a controlled attribution to real data alone: extra optimisation and training distribution both change. A pure synthetic continuation control and multiple seeds can be added later.

The notebook exports thresholded detector precision/recall and body/contact IoU/Dice for detected and oracle boxes. These are not mAP. Initial real scores measure agreement with draft masks and remain provisional. Freeze corrections/protocol before rerunning comparisons and report annotation uncertainty.

Reproduce the dataset:

```bash
python scripts/annotate_real_from_prompts.py --images /path/to/inspection/images --prompts data/annotations/real_v1_prompts.json --output data/real_v1 --cache data/real_mask_cache
python scripts/export_real_dataset.py --dataset data/real_v1 --source-manifest /path/to/inspection/manifest.json
python scripts/build_mixed_dataset.py --synthetic /path/to/synthetic/data --real data/real_v1 --output data/mixed_v2
python scripts/prepare_detection_data.py --dataset data/mixed_v2 --output data/detector_mixed --val-split val_real --test-split test_real
```

The raw instance maps may look black because they contain small numeric IDs. Review the coloured overlays; never replace the training maps with those previews.
