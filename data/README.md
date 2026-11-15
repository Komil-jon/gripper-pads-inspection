# Gripper-pad datasets

All three complete labelled datasets are included in this private repository on
`main` as of **15 November 2026**. A normal clone includes the files; no separate
ZIP download or Git LFS installation is needed.

| Dataset | Images | COCO annotations | Location | Label state |
| --- | ---: | ---: | --- | --- |
| Synthetic v1 | 600 | 1,648 | [synthetic_v1](synthetic_v1/) | Rendered object/contact labels |
| Real batch 1 | 100 | 374 | [real_v1_reviewed](real_v1_reviewed/) | All images and objects approved in the owner's editor |
| Real batch 2 | 98 | 221 | [real_v2_reviewed](real_v2_reviewed/) | All images and objects approved in the owner's editor |
| **Total** | **798** | **2,243** | | |

COCO annotations count pad-body and visible contact-surface regions separately;
they are not an additional count of independent objects or images. These are the
same prepared images used by the existing training pipeline: synthetic images
are 1024 × 768; real photos are upright 1536 × 2048. They are not the original
full-resolution phone files. No images have been resized or re-encoded during
this ingestion.

## Folder contents

Each dataset has:

- `images/`: complete JPEG photographs/renders.
- `all_components/`: 8-bit instance IDs for every labelled component, including hardware.
- `target_instances/`: pad-body instance ID masks.
- `contact_instances/`: visible contact-surface instance ID masks, nested inside the corresponding pad body.
- `metadata/`: per-image object and annotation metadata.
- `annotations_coco.json`: pad-body/contact labels with exact uncompressed, column-major COCO RLE, bounding boxes and areas.
- `<split>.txt`: original frozen train/validation/test/review lists.

Zero means background; nonzero mask values identify instances. A mask may look
black in a normal photo viewer because its IDs are small; do not threshold or
recolour it for training. See [mask format](../docs/mask-format.md).

Synthetic data additionally contains the original scene plan, per-split COCO
exports, worker annotations, validation report and 38 supplied overlay previews.
The original 15 STL models and two source background photographs are included in
[`assets/`](../assets/) for scene generation. These are source assets from the
supplied dataset package; no new licence or redistribution rights are asserted.

## Frozen split counts

| Dataset | Training | Validation | Test | Review only |
| --- | ---: | ---: | ---: | ---: |
| Synthetic v1 | 480 (`train`) | 60 (`val_synthetic`) | 60 (`test_synthetic`) | 0 |
| Real batch 1 | 56 (`train_real`) | 14 (`val_real`) | 17 (`test_real`) | 13 |
| Real batch 2 | 77 (`train_real`) | 0 | 21 (`test_real_v2`) | 0 |

Do not move evaluation/review-only images into training. The second real test set
shares its capture session, backgrounds and specimens with its training set;
these splits do not establish generalisation to a fresh inspection station.
Review approval is not independent metrological verification of boundaries.

## Annotation and collection provenance

- Batch 1 comes from the existing `Gripper_real_v1_reviewed.zip`. Its annotations
  and every mask pixel were checked against all 100 saved approved editor states;
  the archive's image/mask/metadata bytes are preserved.
- Batch 2 was exported using the existing label editor and all 98 saved approved
  review states. Its older `data/real_v2/` local folder contains **draft** labels;
  use `data/real_v2_reviewed/` for current training instead. The export preserves
  the source JPEG bytes and the 77/21 split.
- [annotation_history/](annotation_history/) retains the original draft COCO
  annotations, ID masks, metadata, validation reports and previews for both real
  batches. Its COCO `images/` references use the corresponding reviewed dataset's
  image folder; the photos are stored once. Draft labels are historical, not the
  current ground truth.
- [real_v1_review_edits/](real_v1_review_edits/) and
  [real_v2_review_edits/](real_v2_review_edits/) preserve the actual saved review
  states, including approved masks and revision information. Their `dataset.json`
  files retain the original local editor source paths/fingerprints as provenance.
- [collection/real_v2/](collection/real_v2/) retains the capture plan, per-capture
  settings, materials/backgrounds, outcomes and historical model predictions.
  Those predictions are not the reviewed annotations. Its 98 source JPEGs are
  byte-identical to the reviewed dataset's images and are not duplicated here.

[Ingestion provenance](ingestion_provenance.json) records source archive hashes
and how reviewed exports were obtained. [dataset_manifest.json](dataset_manifest.json)
is the original October synthetic-delivery record; its `training_started=false`
describes that historical delivery, not the current project's training status.

## Verify the complete repository data

```bash
python -m pip install -r requirements-data.txt
python scripts/validate_datasets.py
```

The validator decodes every image and mask, checks original prepared-image
hashes, unique IDs, review flags, split membership, instance nesting, exact
COCO/PNG equality, annotation areas/boxes and the per-file SHA-256 inventories.
The [catalog](dataset_catalog.json) records counts, sizes and inventory locations;
[`manifests/`](manifests/) covers every dataset file and its supporting assets,
label history, review states and batch-2 collection metadata. Regenerate those
inventories only after an intentional dataset update with `--write-manifests`.

## Use the data

```bash
# Detection export: one target_fingertip class; masks remain authoritative.
python scripts/prepare_detection_data.py \
  --dataset data/synthetic_v1 --output data/prepared_detection

# Reproduce the combined v3 data recipe with the original frozen splits.
python scripts/build_mixed_dataset.py \
  --synthetic data/synthetic_v1 \
  --real data/real_v1_reviewed data/real_v2_reviewed \
  --real-train-repeat 4 --output data/mixed_v3
```

Training aliases increase sampling weight, not the number of independent photos.
Generated mixed data, detector exports, caches, model weights, temporary ZIPs and
capture-server tokens remain local artifacts; they are not additional datasets.
