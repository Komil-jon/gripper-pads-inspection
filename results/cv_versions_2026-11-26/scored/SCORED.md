# CV versions scored against the reviewed labels, 26 November 2026 session

Dataset `data/field_tests/2026-11-26_cv_reviewed` (26 photos, 22 pads, owner-reviewed in the label editor). Protocol `scripts/evaluate_pipeline.py`: box match IoU ≥ 0.5, full-image instance IoU (missed and extra regions count). "Reference boxes" gives the U-Net the labelled boxes, so it measures segmentation alone. v4 was trained on station photos of these physical pads (different photos); the other versions never saw the station.

## Detector confidence 0.75

| Version | Precision | Recall | TP / FP / FN | Non-pad photos with a box | Body IoU | Contact IoU | Contact IoU, reference boxes |
| --- | ---: | ---: | --- | --- | ---: | ---: | ---: |
| Synthetic baseline | 0.773 | 0.773 | 17 / 5 / 5 | 1/6 | 0.690 | 0.667 | 0.726 |
| Reviewed-v2 | 0.944 | 0.773 | 17 / 1 / 5 | 1/6 | 0.661 | 0.663 | 0.709 |
| v3 | 1.000 | 0.909 | 20 / 0 / 2 | 0/6 | 0.892 | 0.817 | 0.899 |
| v4 | 1.000 | 0.955 | 21 / 0 / 1 | 0/6 | 0.925 | 0.883 | 0.942 |

## Detector confidence 0.25

| Version | Precision | Recall | TP / FP / FN | Non-pad photos with a box | Body IoU | Contact IoU | Contact IoU, reference boxes |
| --- | ---: | ---: | --- | --- | ---: | ---: | ---: |
| Synthetic baseline | 0.237 | 0.864 | 19 / 61 / 3 | 6/6 | 0.558 | 0.564 | 0.726 |
| Reviewed-v2 | 0.581 | 0.818 | 18 / 13 / 4 | 2/6 | 0.636 | 0.626 | 0.709 |
| v3 | 0.296 | 0.955 | 21 / 50 / 1 | 6/6 | 0.299 | 0.591 | 0.899 |
| v4 | 0.917 | 1.000 | 22 / 2 / 0 | 2/6 | 0.937 | 0.913 | 0.942 |

## Contact IoU by material (single-pad photos; detected boxes at 0.75 / reference boxes)

| Version | PLA | Grey resin | Flexible 80A | Flexible 50A |
| --- | ---: | ---: | ---: | ---: |
| Synthetic baseline | 0.976 / 0.975 | 0.900 / 0.898 | 0.976 / 0.975 | 0.118 / 0.146 |
| Reviewed-v2 | 0.979 / 0.979 | 0.958 / 0.958 | 0.978 / 0.977 | 0.001 / 0.012 |
| v3 | 0.982 / 0.981 | 0.909 / 0.914 | 0.981 / 0.981 | 0.429 / 0.770 |
| v4 | 0.996 / 0.995 | 0.894 / 0.897 | 0.990 / 0.988 | 0.666 / 0.895 |

## Notes

- Images are the original phone photos (`data/field_tests/2026-11-26_cv_raw`, rotation tag applied), the same files the earlier count-based run used. The label editor's copies are re-saved JPEGs, which moves borderline detector scores slightly (reviewed-v2 on B04: 0.788 on the original, 0.738 on the copy), so they are not used for scoring.
- Every missed pad, for every version, is translucent Flexible 50A (B01 is missed by all four). The only false boxes at 0.75 are on photo 23 (a station part) and on Flexible 50A pads split into two boxes or boxed loosely (box IoU < 0.5), which is why the synthetic baseline's 19 boxes on pads count as 17 matches here.
- The labels were drafted from v4's outlines and then reviewed. The final labels agree with those drafts at body IoU 0.925 and contact IoU 0.883 over all 26 photos, about the same as v4's own scores, so v4's IoU may be favoured by the drafting. Precision and recall need only box IoU ≥ 0.5 and are not affected in practice.
- Photos 22 and 23 were labelled as station hardware (non-target); 21 and 24–26 are the empty belt and non-pad objects. Six photos therefore have no pad.
- v4 was trained on station photos of these physical pads (different photos); the other versions never saw the station. One session, 22 pads: a 95 % Wilson interval on v4's recall of 21/22 is about 0.78–0.99.
