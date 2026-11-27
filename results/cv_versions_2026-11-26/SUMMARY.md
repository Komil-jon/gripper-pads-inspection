# CV versions on the station session of 26 November 2026

Detection is scored at one operating confidence for all versions (default 0.75, the
station setting), by counts against the operator's capture list: one box per pad,
none on empty/non-pad photos. Boxes are matched by count only (no reference boxes yet),
so a box on the wrong object is not caught here; the overlays are the visual check.
Stage 2 (body/contact) has no reference masks yet: only coverage is reported.
Stage 3 is reported per detected pad: flagged / within normal against each version's
own threshold. Unknown photos (operator withheld) are reported, not scored.

26 phone photos (12 MP) of the station belt: 18 single pads (A01-A03 scratched), 2 photos with two pads, an empty belt, 3 non-pad objects and 2 objects the operator did not name. Confidence 0.75 for every version.

## Summary

| Version | Pads found (of 22) | Missed | Extra boxes | Non-pad/empty photos with no box | Contact face found | Scratched pads flagged | Intact pads flagged |
| --- | ---: | ---: | ---: | --- | ---: | --- | --- |
| Synthetic baseline | 19 | 3 | 2 | 4/4 | 19/19 | 2/3 (detected 3) | 0/16 |
| Reviewed-v2 | 17 | 5 | 0 | 4/4 | 16/17 | 3/3 (detected 3) | 2/13 |
| v3 | 20 | 2 | 0 | 4/4 | 20/20 | 3/3 (detected 3) | 2/17 |
| v4 | 21 | 1 | 0 | 4/4 | 21/21 | 2/3 (detected 3) | 3/18 |

## Every photo

Cells: boxes at the operating confidence (detection scores); stage 3 per box: F = flagged, ok = within normal, – = not scored.

| # | Content | Synthetic baseline | Reviewed-v2 | v3 | v4 |
| ---: | --- | --- | --- | --- | --- |
| 1 | P02 (PLA), centre | 0.97 ok | 0.96 ok | 0.95 ok | 0.96 ok |
| 2 | P04 (PLA), rotated about 45 deg | 0.96 ok | 0.96 ok | 0.95 ok | 0.95 ok |
| 3 | P08 (PLA), near the side | 0.96 ok | 0.93 ok | 0.93 ok | 0.95 ok |
| 4 | G03 (Grey resin), centre | 0.97 ok | 0.97 ok | 0.97 ok | 0.97 ok |
| 5 | G05 (Grey resin), rotated about 45 deg | 0.97 ok | 0.95 ok | 0.91 ok | 0.93 ok |
| 6 | G07 (Grey resin), near the side | 0.94 ok | 0.94 ok | 0.92 ok | 0.94 ok |
| 7 | G09 (Grey resin), centre | 0.94 ok | 0.94 ok | 0.95 ok | 0.95 ok |
| 8 | A01 (Flexible 80A), scratched | 0.96 F | 0.94 F | 0.94 F | 0.96 F |
| 9 | A02 (Flexible 80A), scratched | 0.97 F | 0.97 F | 0.97 F | 0.97 F |
| 10 | A03 (Flexible 80A), scratched | 0.97 ok | 0.95 F | 0.96 F | 0.97 ok |
| 11 | A04 (Flexible 80A), centre | 0.95 ok | 0.96 ok | 0.95 ok | 0.95 ok |
| 12 | A07 (Flexible 80A), rotated about 45 deg | 0.97 ok | 0.96 ok | 0.96 ok | 0.96 ok |
| 13 | B02 (Flexible 50A), centre | 0.91 ok, 0.77 ok | none | 0.97 ok | 0.98 ok |
| 14 | B04 (Flexible 50A), rotated about 45 deg | 0.95 ok, 0.79 ok | 0.79 F | 0.92 ok | 0.95 ok |
| 15 | B06 (Flexible 50A), near the side | 0.81 ok | none | none | 0.86 F |
| 16 | B08 (Flexible 50A), centre | none | none | 0.80 F | 0.83 F |
| 17 | B10 (Flexible 50A), near the side | 0.80 ok | 0.82 – | 0.94 ok | 0.96 ok |
| 18 | B01 (Flexible 50A), centre | none | none | none | none |
| 19 | P01 (PLA) + G02 (Grey resin) | 0.97 ok, 0.97 ok | 0.97 ok, 0.97 ok | 0.98 ok, 0.96 ok | 0.97 ok, 0.96 ok |
| 20 | A05 (Flexible 80A) + B03 (Flexible 50A) | 0.95 ok | 0.95 F | 0.93 ok, 0.81 F | 0.94 ok, 0.89 F |
| 21 | empty belt | none | none | none | none |
| 22 | unknown (operator withheld: models decide) | none | none | none | none |
| 23 | unknown (operator withheld: models decide) | 0.88 F | 0.77 F | none | none |
| 24 | non-pad object | none | none | none | none |
| 25 | non-pad object | none | none | none | none |
| 26 | non-pad object | none | none | none | none |

## Unnamed photos (22, 23)

The operator did not say what these show; the versions' verdicts at the operating confidence:

- Photo 22: Synthetic baseline: no pad; Reviewed-v2: no pad; v3: no pad; v4: no pad.
- Photo 23: Synthetic baseline: 1 pad box(es), score 0.88; Reviewed-v2: 1 pad box(es), score 0.77; v3: no pad; v4: no pad.

## Time per photo (12 MP, this Mac, all three stages)

| Version | Median s | Max s |
| --- | ---: | ---: |
| Synthetic baseline | 0.51 | 1.15 |
| Reviewed-v2 | 0.32 | 0.62 |
| v3 | 0.35 | 0.72 |
| v4 | 0.36 | 0.66 |

Caveats: one session, 22 pads; detection matched by count; v4 was trained on station photos of these same physical pads (new photos, not seen images), the other versions never saw the station. Body/contact accuracy needs these photos labelled in the label editor.

## Scored against the reviewed labels (27 November 2026)

The 26 photos were reviewed in the label editor (22 pads; photos 22 and 23 are station hardware). Full results, protocol and notes: [scored/SCORED.md](scored/SCORED.md) (`scripts/score_session_versions.py`). Confidence 0.75:

| Version | Precision | Recall | TP / FP / FN | Body IoU | Contact IoU | Contact IoU, reference boxes | Flexible 50A contact IoU, reference boxes |
| --- | ---: | ---: | --- | ---: | ---: | ---: | ---: |
| Synthetic baseline | 0.773 | 0.773 | 17 / 5 / 5 | 0.690 | 0.667 | 0.726 | 0.146 |
| Reviewed-v2 | 0.944 | 0.773 | 17 / 1 / 5 | 0.661 | 0.663 | 0.709 | 0.012 |
| v3 | 1.000 | 0.909 | 20 / 0 / 2 | 0.892 | 0.817 | 0.899 | 0.770 |
| v4 | 1.000 | 0.955 | 21 / 0 / 1 | 0.925 | 0.883 | 0.942 | 0.895 |

Every missed pad is translucent Flexible 50A. On PLA, grey resin and Flexible 80A every version segments the contact face well (IoU 0.89–1.00 with reference boxes); the versions differ on Flexible 50A, which only the station-trained v4 segments well. The labels were drafted from v4's outlines, so v4's IoU may be favoured (final labels agree with the drafts at contact IoU 0.883).

