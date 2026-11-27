# Station session, 26 November 2026: the real test of every version

Every photo taken in this session is new to every model, so it is the first fair test of v4 (v4 trained on all batch 3 photos, so the earlier station photos are in-sample for it). One set of photos is scored offline by each version; the live Studio view uses one model only.

## Ready on the laptop

- Live model in Studio: **v4** (`weights/active.json`). Detector confidence 0.75, U-Net threshold 0.5, PatchCore operating threshold 2.72 (90th percentile of held-out undamaged scores; to be confirmed today).
- Versions for the offline comparison: `weights/synthetic_baseline`, `weights/v3`, `weights/v4` (also `weights/reviewed_v2` if wanted). Fingerprints in each folder's `installed_models.json` and in [model-versions.md](model-versions.md).
- Station calibration from 24 Nov is saved (`outputs/studio/station.local.json`): 147.29 pulses/mm, stop line clearance 2 mm, tolerance ±0.5 mm. Re-run **Setup** in Studio if the phone mount or camera height moved.

## What to capture

1. **Same camera height for the whole session** (35 cm as last time); note it.
2. **Intact pads, every material:** each design once, placed on the belt as in operation. Repeat a few in a different position or rotation.
3. **Scratched pads of several materials** (PLA, grey resin, Flexible 80A, Flexible 50A): a fresh scratch, a faint one and a deep one if possible. Photograph each **before and after** scratching, so the same pad is seen intact and damaged. Three scratched pads of one material are all we have so far; this is what decides the PatchCore threshold.
4. **A few non-target photos** (empty belt, station parts) for false positives.
5. Write down the photo order (material, pad, intact/scratched) as you go; the manifest is built from it by capture order.
6. Optional, if time allows: the positioning trials from the 40-run sheet (`docs/integration/positioning_pilot_run_sheet.csv`), then **Export CSV** in Studio.

## After the session

Send the phone export ZIP and the photo order. Then:

```bash
# manifest from the photo order (plan JSON written from your list)
.venv/bin/python scripts/build_field_test_manifest.py data/field_tests/2026-11-26_raw --plan data/field_tests/2026-11-26_plan.json --output data/field_tests/2026-11-26_manifest
# the same photos through each version (input 768, confidence 0.75)
for v in synthetic_baseline v3 v4; do
  .venv/bin/python scripts/analyse_field_test.py run --manifest data/field_tests/2026-11-26_manifest.json --raw data/field_tests/2026-11-26_raw --output results/field_test_2026-11-26/$v --sizes 768 --model-dir weights/$v
done
```

Labels are drafted for the label editor and reviewed by you before any number is reported; draft-label numbers stay marked provisional.

## What happened (results)

- Positioning, 20 pads (5 per material): `results/station_positioning_2026-11-26/SUMMARY.md`. All 20 stopped before the stop line; 12 within ±0.5 mm of the target. Per-pad ruler readings were not recorded.
- Calibration repeatability, 10 runs: `results/calibration_repeatability_2026-11-26/SUMMARY.md` (belt 148.18 ± 0.32 pulses/mm).
- CV, all four versions on 26 new photos: `results/cv_versions_2026-11-26/SUMMARY.md`; photos in `data/field_tests/2026-11-26_cv_raw`, label review in `data/field_tests/2026-11-26_cv_label_review` (drafts from v4), reviewed labels in `data/field_tests/2026-11-26_cv_reviewed`, scores against them in `results/cv_versions_2026-11-26/scored/SCORED.md`.
- Raw station data (trials, frames, calibration history, settings, log): `results/station_2026-11-26/`.
- The CV photos were taken with the phone's own camera app rather than through the analysis commands above; `scripts/compare_versions_on_session.py` ran every version on them instead.
