# Calibration repeatability, 26 November 2026

10 full calibrations (camera from the checkerboard, then belt scale from 9 camera-measured moves), pressed one after another with the board left on the belt. Source: `results/station_2026-11-26/raw/calibration_history.jsonl` (`scripts/station/summarise_calibration_history.py`).

| Run | Camera check max / RMS (mm) | Belt (pulses/mm) | Fit residual max (mm) | Belt angle (deg) | Board returns |
| ---: | --- | ---: | ---: | ---: | ---: |
| 1 | 0.235 / 0.085 | 147.68 | 0.176 | -0.02 | 1 |
| 2 | 0.302 / 0.111 | 148.81 | 0.091 | +0.05 | 6 |
| 3 | 0.211 / 0.079 | 148.27 | 0.206 | +0.01 | 1 |
| 4 | 0.199 / 0.077 | 148.29 | 0.198 | -0.00 | 1 |
| 5 | 0.216 / 0.090 | 147.89 | 0.263 | -0.02 | 2 |
| 6 | 0.206 / 0.077 | 148.32 | 0.148 | +0.01 | 1 |
| 7 | 0.195 / 0.076 | 148.28 | 0.169 | +0.01 | 1 |
| 8 | 0.185 / 0.077 | 148.32 | 0.200 | -0.01 | 1 |
| 9 | 0.233 / 0.088 | 147.80 | 0.100 | +0.00 | 1 |
| 10 | 0.198 / 0.080 | 148.18 | 0.186 | +0.00 | 1 |

Belt scale: mean 148.18 pulses/mm, SD 0.32 (0.22 %), range 147.68-148.81. Over a 240 mm approach the SD corresponds to 0.53 mm.
Camera check error (31 unused corners): max 0.185-0.302 mm.
Independent ruler checks: none recorded in this series.
