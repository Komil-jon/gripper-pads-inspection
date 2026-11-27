# 26 November 2026 station session, reviewed labels

Export of the label editor after the owner's review of all 26 photos (22 pads; photos 22–26 and the empty belt 21 have no pad, with station hardware marked as non-target). Edits are in `../2026-11-26_cv_label_review_edits/`; the drafts came from v4 (`../2026-11-26_cv_label_review/`).

- `annotations_coco.json`: every photo is in split `test_station_2026_11_26`; the operator's condition (intact / damaged / none / unknown) is kept as `condition`.
- `images/`: links to the original phone photos in `../2026-11-26_cv_raw/` (their EXIF rotation tag makes them 3060 × 4080 upright, matching the masks).
- Scored by `scripts/score_session_versions.py` → `results/cv_versions_2026-11-26/scored/`.
- The "AI visual review" notes inside each image's metadata describe the earlier draft-correction pass (`../2026-11-26_cv_ai_review/`); the owner then reviewed, corrected and approved every image (27 November 2026).
