# Conveyor field-test review — 24 November 2026

> **Update, 24 November 2026:** the Field tests tab described below was removed from Studio. Review labels in the label editor instead (see [field-test-35cm.md](field-test-35cm.md)); the command-line audit at the end of this page still works. The steps below are kept as a record of how this batch was reviewed.

Open **Inspection control → Field tests** after starting `Start_studio.command`.

1. Import the original Android field-test ZIP (up to 256 MB). The ZIP is retained byte-for-byte, and its manifest, photos, masks, overlays and frozen model profile are checked. Repeat imports are idempotent.
2. For the 24 November batch, import `reference_reviews.json` from the supplied results pack. It contains a separate dated declaration that every specimen was undamaged, plus 37 independently seeded body/box **drafts**. Original unknown conditions remain unchanged. Contact-face labels are still pending; draft contours are not owner-approved ground truth.
3. Filter all/no-detection/flagged/unreviewed trials. View the original or saved model overlay. Reference geometry is green/blue/magenta; optional prediction boxes are dashed amber. **Zoom to selected pad** supports precise tracing; **Full image** returns to the whole scene.
4. Correct the reference box, draw body/contact polygons and holes, then check only the references actually verified. A hidden contact face can have an explicitly checked empty mask. Never copy the predicted masks and score them against themselves.
5. Save labels. Reference metrics update only for checked images. Box matching uses one-to-one IoU ≥0.5; precision/recall/F1 count extras and misses. Body/contact IoU is full-image union IoU over the independently checked subset, including extra predicted regions and missed labelled regions. The report states each labelled denominator. Excluded/unavailable trials remain visible but do not silently count as true negatives.
6. Export results and labels. A sidecar is bound to the exact source ZIP hash. Review revisions are retained; stale saves are rejected. Original predictions never change when labels or known conditions are corrected.

**Compare detector thresholds** runs a separate detector-only experiment using the same checkpoint hash. Choose input 768 (original), 1024 or 1280; each completed experiment is retained separately, with the latest comparison displayed. Candidates are generated at confidence 0.05, then filtered at multiple thresholds. Model masks and PatchCore scores from the original phone session remain unchanged. Draft TP/FP/missed counts are exploratory until their boxes are checked; frames with any detection can contain only a hardware false positive. The runtime and model hash are recorded.

Changing the production confidence still requires a new capture-server invocation/session, for example `bash Start_field_test_server.command --inspection-confidence 0.70`. The phone freezes the profile on first successful inspection; do not overwrite an existing session's profile. No production default was changed by this review feature.

## First batch: observed saved baseline

The uploaded ZIP has **37 images**, not the planned 50. Each original was visually checked to contain one pad. All have an inspection result at confidence **0.75**, segmentation threshold **0.5** and provisional PatchCore threshold **2.8677039146**.

| Recorded material | Images | Retained detections | No detection | PatchCore false alarms among scored surfaces |
| --- | ---: | ---: | ---: | ---: |
| PLA | 9 | 7 | 2 | 0 / 7 |
| Grey resin | 10 | 6 | 4 | 0 / 6 |
| Flexible 80A v2 | 8 | 4 | 4 | 1 / 4 |
| Flexible 50A | 10 | 5 | 5 | 1 / 5 |
| Total | 37 | 22 | 15 | 2 / 22 |

Image detection coverage is **59.5%**. The raw false-alarm rate among scored, owner-declared intact surfaces is **9.1%**, with 15 pads unassessed by later stages. Twenty trials returned a normal surface verdict. Recorded mean/median model inference is **231.5 / 254.8 ms**, including cheap zero-detection frames and the initial warm-up; this is not phone-to-Mac round-trip latency.

Trial 24 (`FLEX80-P05-A`) scored **3.32584** with a predicted body/contact area of only **4,862 / 452 pixels**, visibly smaller than the pad. Check the contact extraction before including that score in a normal-surface calibration set. Trial 36 (`FLEX-P09-A`) scored **2.95518** and is the second raw false alarm. Both remain in the results.

The exact detector checkpoint was recovered from the original v3 training run. Its SHA-256 matches the phone export. A separate CPU rerun reproduced all 37 original detection counts and all 22 retained boxes at 0.75 (box IoU >0.9999; maximum confidence difference below 0.000001). The runtime differs from the original MPS run and is recorded in the experiment.

| Confidence | Retained boxes | Draft pad matches at IoU ≥0.5 | Draft extras | Draft misses |
| --- | ---: | ---: | ---: | ---: |
| 0.75 | 22 | 22 | 0 | 15 |
| 0.70 | 28 | 26 | 2 | 11 |
| 0.50 | 81 | 30 | 51 | 7 |
| 0.25 | 118 | 33 | 85 | 4 |
| 0.05 | 251 | 35 | 216 | 2 |

A further detector-only diagnostic at **input 1280** gave **34 draft matches, no extras and 3 misses at confidence 0.75**, compared with 22 matches at the original input 768. At input 1280/confidence 0.70 it gave 34 matches and one extra. These are provisional box results; stage-2 masks and PatchCore were not rerun for the extra detections. The two input sizes must not be mixed into a single result row.

For a new exploratory phone session, keep confidence 0.75 and use `bash Start_field_test_server.command --size 1280 --inspection-confidence 0.75`. The `--size` setting now reaches all-three-stage inference and is recorded/frozen in its profile. Start a **new** session after updating the code or changing size; the original session remains immutable. Larger input can increase inference time. Check independent labels and evaluate on a new batch before adopting it as the final operating point.

These draft matches are a diagnostic comparison, not final benchmark metrics. Lowering confidence alone cannot establish that every pad is correctly detected. Several extra boxes cover stands and frame edges. Consider an independently defined conveyor ROI and additional labelled station-background examples, then freeze the choice and evaluate on a new session with empty-belt/clutter negatives. Keep the frozen 0.75 baseline as the original result.

The source export contains predictions and subjective review slots, but no checked reference boxes/masks. Consequently final box-matched precision/recall, body/contact IoU and mAP are pending annotation review. Earlier preliminary-report metrics describe different labelled data and must not be transferred into this conveyor row. With only intact specimens, damage sensitivity, balanced accuracy and AUROC are undefined. Reusing this batch to tune thresholds makes the tuned comparison development/calibration data.

## Preparing the scratch experiment

Keep physical specimen IDs unchanged across intact and scratched states. Photograph paired views under the same mount, lighting, material and exposure; record known condition and what was done. Check localisation/contact extraction before using an anomaly score. Reserve separate specimens for threshold calibration and final testing, and include empty-belt scenes for detection false positives. A higher threshold that removes all intact alarms here might also hide real scratches; determine that trade-off using damaged examples. PatchCore scores unusual appearance, not scratch depth or mechanical strength.

## Reproducible command-line audit

```sh
.venv/bin/python scripts/audit_field_test.py /path/to/Gripper_field_test.zip \
  --output outputs/field_audit \
  --all-undamaged-note 'Operator confirmed the entire uploaded batch was undamaged.' \
  --references /path/to/reference_reviews.json \
  --detector weights/v3/detector.pt
```

Omit the optional declaration/references/detector arguments when they are unavailable. The report includes an HTML image review, all-trial CSV, JSON summary, threshold table and portable review sidecars. It does not create approved reference labels or alter trained weights.
