# PatchCore input size and memory bank, 26 Nov station session

Test: 22 reviewed contact faces (3 scratched Flexible 80A, 19 undamaged), no test photo in any memory bank. Limits per model from its own held-out undamaged faces: damaged = maximum, check = 75th percentile. 256-pixel batches 1+2 is the v3 model built on Colab; every other model was built locally with the same settings.

| Memory bank | Size (px) | AUROC | AUROC without Flexible 50A | Scratches damaged / check / pass | Undamaged pass / check / damaged | Limits (check / damaged) |
| --- | ---: | ---: | ---: | --- | --- | --- |
| batches 1+2 | 192 | 0.842 | 1.000 | 2 / 1 / 0 | 9 / 6 / 4 | 2.59 / 2.94 |
| batches 1+2 | 256 | 0.860 | 1.000 | 3 / 0 / 0 | 10 / 5 / 4 | 2.63 / 2.87 |
| batches 1+2 | 384 | 0.789 | 1.000 | 0 / 3 / 0 | 11 / 4 / 4 | 2.64 / 3.05 |
| batches 1+2 | 512 | 0.754 | 1.000 | 1 / 2 / 0 | 6 / 9 / 4 | 2.64 / 3.00 |
| batches 1+2+3 | 192 | 0.842 | 1.000 | 0 / 1 / 2 | 15 / 4 / 0 | 2.71 / 3.14 |
| batches 1+2+3 | 256 | 0.842 | 1.000 | 1 / 2 / 0 | 15 / 0 / 4 | 2.62 / 2.86 |
| batches 1+2+3 | 384 | 0.807 | 1.000 | 1 / 2 / 0 | 14 / 2 / 3 | 2.61 / 2.90 |
| batches 1+2+3 | 512 | 0.807 | 1.000 | 0 / 3 / 0 | 13 / 3 / 3 | 2.73 / 3.00 |
| batches 2+3 | 192 | 0.754 | 0.944 | 0 / 3 / 0 | 14 / 3 / 2 | 2.60 / 3.01 |
| batches 2+3 | 256 | 0.825 | 1.000 | 1 / 2 / 0 | 13 / 3 / 3 | 2.58 / 2.93 |
| batches 2+3 | 384 | 0.807 | 0.972 | 0 / 3 / 0 | 12 / 6 / 1 | 2.62 / 3.13 |
| batches 2+3 | 512 | 0.789 | 1.000 | 0 / 3 / 0 | 13 / 4 / 2 | 2.70 / 3.11 |
