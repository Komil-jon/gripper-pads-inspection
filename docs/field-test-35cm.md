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

## Review the draft labels in Studio

The draft labels in `results/field_test_2026-11-24_35cm/labels/reference_reviews_DRAFT.json` were made **without the trained models**: the belt strip was found by thresholding, and the pad body is the largest bright region on it. Contact outlines are only the body outline shrunk inwards, so redraw every contact face. Body drafts are known to miss shadowed side walls on some grey resin pads (photos 12, 13, 16) and part of photo 4. See `labels/draft_preview.jpg`.

1. `git pull`, then double-click **Start_studio.command**. Open <http://127.0.0.1:8771> → **Inspection control → Field tests**.
2. **Import phone ZIP** → choose `~/Downloads/Gripper_field_test_1795532562359.zip`. It must be this exact original file: the labels are bound to its SHA-256, and a re-zipped folder will be rejected.
3. In the batch list choose **Conveyor test · 2026-11-24 · 50 trials**. Batch 1 has the same name with 37 trials.
4. **Import reference reviews** → choose `results/field_test_2026-11-24_35cm/labels/reference_reviews_DRAFT.json`.
5. **Do not press "Declare this batch undamaged".** Three pads are damaged; conditions are already set per photo.
6. Studio shows "unavailable" and 0 detections for every trial, because the phone saved offline without inference. This is expected. The model predictions are in `results/field_test_2026-11-24_35cm/overlays/size_*/`. The trial title still shows the app placeholder `PLA-P01-A`; the true specimen is in the **notes** box.
7. For each of trials 1–40:
   - Check the **condition** drop-down: intact, or damaged for trials 20–22. Correct it if the physical pad differs.
   - **Zoom to selected pad.** If the green box is wrong, set draw mode to box and drag a new one; it replaces the old box. If you change the body outline, redraw the box to match.
   - Body: if wrong, choose draw mode **body**, **Clear selected geometry**, click the outline vertices, then **Finish polygon**. Use **Draw a cutout / hole** for through-holes, such as the perforated grey design in photo 19.
   - Contact: choose draw mode **contact**, **Clear selected geometry**, and trace the visible contact face only. Exclude mounting flanges, lips and side walls. If no contact face is visible, leave it empty.
   - Tick **I checked every reference box and the target count**, **I checked this object's body outline** and **I checked this object's visible contact outline**. Only ticked items are used.
   - **Save independent labels**, then **Next**.
8. For trials 19 and 41–50 (no pads): keep zero objects, set the condition to unknown, tick **I checked every reference box and the target count** and save. Every model box on these photos then counts as a false positive.
9. **Export results & labels.** Unzip the download and copy its `reference_reviews.json` to `results/field_test_2026-11-24_35cm/labels/reference_reviews_REVIEWED.json`.
10. Recompute everything from your labels only:

```bash
.venv/bin/python scripts/analyse_field_test.py score --manifest data/field_tests/2026-11-24_35cm_manifest.json --output results/field_test_2026-11-24_35cm --references results/field_test_2026-11-24_35cm/labels/reference_reviews_REVIEWED.json --label-status reviewed
.venv/bin/python scripts/analyse_field_test.py report --output results/field_test_2026-11-24_35cm
```

In reviewed mode, a photo contributes to precision/recall only if its boxes are ticked, and to IoU only if every body (or contact) outline on it is ticked. The SUMMARY banner then changes from DRAFT to REVIEWED.
