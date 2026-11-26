# Camera-guided positioning, station session 26 November 2026

Final position of each pad from the camera frame after its last move (re-measured with `scripts/station/recover_final_positions.py`; identical to Studio's live value on all 10 completed runs). Position is relative to the stop target, which is 2.0 mm before the marked stop line: + past the target, - short of it. One row per pad: its last run in which the belt moved. Every run, including refused and unmoved ones, is in `all_runs.csv`. Runs were before the approach-margin and reverse fixes.

| Pad | Material | Final position vs target (mm) | Distance to stop line (mm) | Result | Runs | Ruler (mm) |
| --- | --- | ---: | ---: | --- | ---: | --- |
| P01 | PLA | +0.04 | 1.96 before | at target (within tolerance) | 3 | |
| P02 | PLA | +0.59 | 1.41 before | past target, before the line | 1 | |
| P03 | PLA | +0.31 | 1.69 before | at target (within tolerance) | 1 | |
| P05 | PLA | +0.12 | 1.88 before | at target (within tolerance) | 1 | |
| P06 | PLA | -0.15 | 2.15 before | at target (within tolerance) | 1 | |
| P07 | PLA | +1.26 | 0.73 before | past target, before the line | 2 | |
| P09 | PLA | +0.27 | 1.73 before | at target (within tolerance) | 1 | |
| G01 | Grey resin | +0.92 | 1.08 before | past target, before the line | 2 | |
| G02 | Grey resin | -0.16 | 2.16 before | at target (within tolerance) | 1 | |
| G04 | Grey resin | -0.17 | 2.17 before | at target (within tolerance) | 1 | |
| G06 | Grey resin | +1.22 | 0.78 before | past target, before the line | 8 | |
| G08 | Grey resin | +0.17 | 1.83 before | at target (within tolerance) | 2 | |
| A01 | Flexible 80A | +0.93 | 1.07 before | past target, before the line | 1 | |
| A03 | Flexible 80A | +0.83 | 1.17 before | past target, before the line | 1 | |
| A05 | Flexible 80A | +0.06 | 1.94 before | at target (within tolerance) | 1 | |
| B01 | Flexible 50A | -5.58 | 7.58 before | short of target | 5 | |
| B03 | Flexible 50A | +0.17 | 1.83 before | at target (within tolerance) | 1 | |
