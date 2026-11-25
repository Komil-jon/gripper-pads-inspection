# Model versions on the real test sets

Protocol: `scripts/evaluate_pipeline.py`, box match IoU ≥ 0.5, full-image instance IoU (missed and extra regions included). Confidence 0.25 repeats the earlier comparison; 0.75 is the frozen station operating point. "Reference boxes" gives the U-Net the labelled boxes, measuring segmentation alone. Test sets measure different conditions and are not pooled.

## Hand-held, batch 1 (17 photos)

Detector confidence 0.25:

| Version | Precision | Recall | TP / FP / FN | Body IoU | Contact IoU | Contact IoU, reference boxes |
| --- | ---: | ---: | --- | ---: | ---: | ---: |
| synthetic_baseline | 0.732 | 0.774 | 41 / 15 / 12 | 0.418 | 0.274 | 0.837 |
| first_mixed | 0.913 | 0.792 | 42 / 4 / 11 | 0.599 | 0.462 | 0.863 |
| reviewed_v2 | 0.898 | 0.830 | 44 / 5 / 9 | 0.640 | 0.617 | 0.909 |
| v3 | 0.915 | 0.811 | 43 / 4 / 10 | 0.579 | 0.525 | 0.893 |

Detector confidence 0.75:

| Version | Precision | Recall | TP / FP / FN | Body IoU | Contact IoU | Contact IoU, reference boxes |
| --- | ---: | ---: | --- | ---: | ---: | ---: |
| synthetic_baseline | 0.944 | 0.642 | 34 / 2 / 19 | 0.381 | 0.259 | 0.837 |
| first_mixed | 1.000 | 0.623 | 33 / 0 / 20 | 0.375 | 0.268 | 0.863 |
| reviewed_v2 | 0.971 | 0.623 | 33 / 1 / 20 | 0.362 | 0.272 | 0.909 |
| v3 | 0.969 | 0.585 | 31 / 1 / 22 | 0.360 | 0.269 | 0.893 |

## Hand-held, batch 2 (21 photos)

Detector confidence 0.25:

| Version | Precision | Recall | TP / FP / FN | Body IoU | Contact IoU | Contact IoU, reference boxes |
| --- | ---: | ---: | --- | ---: | ---: | ---: |
| synthetic_baseline | 0.923 | 0.500 | 12 / 1 / 12 | 0.468 | 0.485 | 0.493 |
| first_mixed | 0.615 | 0.333 | 8 / 5 / 16 | 0.283 | 0.307 | 0.479 |
| reviewed_v2 | 0.900 | 0.375 | 9 / 1 / 15 | 0.298 | 0.326 | 0.528 |
| v3 | 0.923 | 1.000 | 24 / 2 / 0 | 0.960 | 0.895 | 0.895 |

Detector confidence 0.75:

| Version | Precision | Recall | TP / FP / FN | Body IoU | Contact IoU | Contact IoU, reference boxes |
| --- | ---: | ---: | --- | ---: | ---: | ---: |
| synthetic_baseline | 0.900 | 0.375 | 9 / 1 / 15 | 0.378 | 0.393 | 0.493 |
| first_mixed | 0.750 | 0.125 | 3 / 1 / 21 | 0.162 | 0.157 | 0.479 |
| reviewed_v2 | 0.667 | 0.083 | 2 / 1 / 22 | 0.107 | 0.103 | 0.528 |
| v3 | 1.000 | 1.000 | 24 / 0 / 0 | 0.962 | 0.895 | 0.895 |

## Conveyor station, batch 3 (19 photos of 8 pads; earlier models never trained on them)

Detector confidence 0.25:

| Version | Precision | Recall | TP / FP / FN | Body IoU | Contact IoU | Contact IoU, reference boxes |
| --- | ---: | ---: | --- | ---: | ---: | ---: |
| synthetic_baseline | 0.165 | 0.941 | 16 / 81 / 1 | 0.435 | 0.535 | 0.888 |
| first_mixed | 0.319 | 0.882 | 15 / 32 / 2 | 0.658 | 0.753 | 0.876 |
| reviewed_v2 | 0.294 | 0.882 | 15 / 36 / 2 | 0.682 | 0.761 | 0.885 |
| v3 | 0.250 | 1.000 | 17 / 51 / 0 | 0.482 | 0.516 | 0.872 |

Detector confidence 0.75:

| Version | Precision | Recall | TP / FP / FN | Body IoU | Contact IoU | Contact IoU, reference boxes |
| --- | ---: | ---: | --- | ---: | ---: | ---: |
| synthetic_baseline | 0.444 | 0.941 | 16 / 20 / 1 | 0.693 | 0.691 | 0.888 |
| first_mixed | 0.933 | 0.824 | 14 / 1 / 3 | 0.789 | 0.886 | 0.876 |
| reviewed_v2 | 0.875 | 0.824 | 14 / 2 / 3 | 0.784 | 0.878 | 0.885 |
| v3 | 1.000 | 0.882 | 15 / 0 / 2 | 0.869 | 0.781 | 0.872 |

