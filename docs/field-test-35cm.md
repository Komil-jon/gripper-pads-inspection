# Field test at 35 cm — 24 November 2026

Second conveyor batch with the phone fixed 35 cm above the belt (scanCONTROL 2700-100 working distance). Results: [results/field_test_2026-11-24_35cm/SUMMARY.md](../results/field_test_2026-11-24_35cm/SUMMARY.md).

## Data

- Original phone ZIP: `Gripper_field_test_1795532562359.zip`, SHA-256 `1ac5f77b14d6908b08a2f1b6e55601624410513ff6798ab993f1d9ae3e5af492` (167 MB; above GitHub's 100 MB file limit, so the ZIP itself is not in Git). Its unzipped contents are in [data/field_tests/2026-11-24_35cm_raw/](../data/field_tests/2026-11-24_35cm_raw/), checked byte-identical to the ZIP entries.
- The session was recorded with a placeholder specimen (`PLA-P01-A`, condition unknown) on every photo. Specimen identity was applied afterwards by capture order: trial indices 1–50 are contiguous and capture timestamps strictly increase with them. The visible sequence did not match the first written plan; I checked it photo by photo and confirmed the order: PLA P01–P09, grey resin P01–P09, an out-of-catalogue part (photo 19, see below), Flexible 80A v2 P01–P03 (scratched), P04–P08, Flexible 50A P01–P10, PLA P01–P03 repeats, then 10 negatives. This matches batch 1's order for photos 1–37.
- Photo 19 was registered as grey resin P10 in both batches, but it is a curved, perforated part with a hook. Grey resin P10 in the training photos is a plain V-groove block (4 scenes, all labelled as target pads). I confirmed it is not a target pad, so photo 19 is treated as a non-target photo: 36 physical specimens in 39 pad photos, plus 11 non-target photos.
- Manifest: [2026-11-24_35cm_manifest.csv](../data/field_tests/2026-11-24_35cm_manifest.csv) / `.json` (trial, specimen, material, condition, repeat index, negative flag, SHA-256), built by `scripts/build_field_test_manifest.py` from [the plan](../data/field_tests/2026-11-24_35cm_plan.json).

## Reproduce

```bash
.venv/bin/python scripts/analyse_field_test.py run --manifest data/field_tests/2026-11-24_35cm_manifest.json --raw data/field_tests/2026-11-24_35cm_raw --output results/field_test_2026-11-24_35cm
.venv/bin/python scripts/analyse_field_test.py timing --manifest data/field_tests/2026-11-24_35cm_manifest.json --raw data/field_tests/2026-11-24_35cm_raw --output results/field_test_2026-11-24_35cm
.venv/bin/python scripts/compare_field_batches.py --baseline-zip ~/Downloads/Gripper_field_test_1795525453860.zip --per-photo results/field_test_2026-11-24_35cm/tables/per_photo.csv --output results/field_test_2026-11-24_35cm/tables/batch1_vs_35cm_by_specimen.csv
```

## Review the draft labels in the label editor

The draft labels were made **without the trained models**: the belt strip was found by thresholding, and the pad body is the largest bright region on it. Contact masks are only the body shrunk inwards, so redraw every contact face. Body drafts are known to miss shadowed side walls on some grey resin pads (photos 12, 13, 16) and part of photo 4. See `results/field_test_2026-11-24_35cm/labels/draft_preview.jpg`.

The review dataset is [data/field_tests/2026-11-24_35cm_label_review/](../data/field_tests/2026-11-24_35cm_label_review/). Its images link to the untouched originals and are named `trial_NN_<specimen>`. The **split** label above each image shows the known condition: intact, damaged or negative. Rebuild it with `scripts/field_label_review.py` if the drafts change.

1. `git pull`, then in Terminal inside the project:

```bash
bash Start_label_editor.command --dataset data/field_tests/2026-11-24_35cm_label_review --tag field_35cm_2026-11-24 --edits data/field_tests/2026-11-24_35cm_label_review_edits
```

   The editor opens at <http://127.0.0.1:8765>. Edits autosave to `data/field_tests/2026-11-24_35cm_label_review_edits/`. Wait for **Saved locally** before closing Terminal.
2. For each pad photo (trials 1–18 and 20–40), read the yellow note:
   - **Object body:** check that it covers the whole pad, including shadowed side walls. If not, fix it with Polygon (Replace, Add area or Subtract) or the brush and eraser. Holes: Subtract.
   - **Contact surface:** **Clear surface**, then trace only the visible contact face with Polygon. Exclude mounting flanges, lips and side walls. If no contact face is visible, leave it empty.
   - Tick the pad's checkbox, then **Approve image & next** (`A`).
   - If you find a second pad, use **Add pad**. If something is not a pad, delete it or set it to *Related hardware / distractor*.
3. For trials 19 and 41–50 (no pad), the image has no objects. Check that, then **Approve image & next**.
4. When all 50 are approved, click **Export dataset** and save `Gripper_field_35cm_2026-11-24_reviewed.zip` as `results/field_test_2026-11-24_35cm/labels/label_editor_reviewed.zip`.
5. Recompute everything from your labels only:

```bash
.venv/bin/python scripts/analyse_field_test.py score --manifest data/field_tests/2026-11-24_35cm_manifest.json --output results/field_test_2026-11-24_35cm --references results/field_test_2026-11-24_35cm/labels/label_editor_reviewed.zip --label-status reviewed
.venv/bin/python scripts/analyse_field_test.py report --output results/field_test_2026-11-24_35cm
```

In reviewed mode, a photo counts towards precision/recall only if you approved it, and towards body/contact IoU only if its pad is ticked. Reference boxes are taken from your body masks. The SUMMARY banner then changes from DRAFT to REVIEWED.
