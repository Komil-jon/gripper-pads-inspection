# Stage 3 (PatchCore) per pipeline version

Compare the PatchCore (stage 3) model of every pipeline version on surfaces no memory bank saw.

Each version's memory bank holds undamaged contact faces from the data that version was
trained with. Scoring uses the owner-reviewed contact masks, so stage 3 is measured on
its own (detector/U-Net errors excluded). Surfaces used:
  intact  - every visible contact face in test_real (batch 1) and test_real_v2 (batch 2);
            no memory bank used these test splits
  damaged - the three scratched Flexible 80A v2 pads (35 cm, trials 20-22), excluded from
            every memory bank

| Version | Memory bank (faces / patches) | Threshold | Intact false alarms | Scratched pads flagged | Scratched scores | Intact median / max | AUROC (exploratory) |
| --- | --- | ---: | --- | --- | --- | --- | ---: |
| synthetic_baseline | 506 / 33502 | 2.961 | 12/52 | 0/3 | 2.83, 2.90, 2.65 | 2.64 / 3.83 | 0.64 |
| reviewed_v2 | 62 / 4070 | 2.815 | 17/52 | 2/3 | 3.16, 2.94, 2.76 | 2.59 / 3.79 | 0.77 |
| v3 | 129 / 9740 | 2.868 | 1/52 | 2/3 | 2.94, 2.95, 2.59 | 2.46 / 2.97 | 0.91 |
| v4 | 179 / 13739 | 2.858 | 1/52 | 0/3 | 2.74, 2.73, 2.33 | 2.47 / 2.87 | 0.71 |

Intact false alarms by material:

- synthetic_baseline: Flexible 50A 5/5, Grey resin 1/6, PLA 1/4, mixed 5/9, unrecorded 0/28
- reviewed_v2: Flexible 50A 5/5, Grey resin 3/6, PLA 2/4, mixed 6/9, unrecorded 1/28
- v3: Flexible 50A 1/5, Grey resin 0/6, PLA 0/4, mixed 0/9, unrecorded 0/28
- v4: Flexible 50A 0/5, Grey resin 0/6, PLA 0/4, mixed 0/9, unrecorded 1/28

Three scratched pads of one material cannot establish damage sensitivity; the fresh station session with scratched pads of several materials is the real test.
