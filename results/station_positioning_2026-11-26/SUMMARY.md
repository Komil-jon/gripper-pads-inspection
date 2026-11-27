# Camera-guided positioning, station session 26 November 2026

Final position of each pad, re-measured from the camera frame after its last move (`scripts/station/recover_final_positions.py`; equal to Studio's live value on every completed run, largest difference 0.000 mm). Position is relative to the stop target, 2.0 mm before the marked stop line: + past the target, - short of it; tolerance ±0.5 mm. One row per pad: its last run in which the belt moved. Every run (refused, unmoved, repeated) is in `all_runs.csv`.

| Pad | Material | Final vs target (mm) | Before the stop line by (mm) | Result | Moves logged (reverse) | Runs | Software | Ruler (mm) |
| --- | --- | ---: | ---: | --- | --- | ---: | --- | --- |
| P01 | PLA | +0.04 | 1.96 | at target (within tolerance) | 1 (0) | 3 | original: fixed 5 mm approach margin, forward only | |
| P02 | PLA | +0.59 | 1.41 | past target, before the line | 1 (0) | 1 | original: fixed 5 mm approach margin, forward only | |
| P03 | PLA | +0.31 | 1.69 | at target (within tolerance) | 1 (0) | 1 | original: fixed 5 mm approach margin, forward only | |
| P05 | PLA | +0.12 | 1.88 | at target (within tolerance) | 1 (0) | 1 | original: fixed 5 mm approach margin, forward only | |
| P06 | PLA | -0.15 | 2.15 | at target (within tolerance) | 2 (0) | 1 | original: fixed 5 mm approach margin, forward only | |
| P07 | PLA | +1.26 | 0.74 | past target, before the line | 0 (0) | 2 | original: fixed 5 mm approach margin, forward only | |
| P09 | PLA | +0.27 | 1.73 | at target (within tolerance) | 3 (0) | 1 | original: fixed 5 mm approach margin, forward only | |
| G01 | Grey resin | +0.92 | 1.08 | past target, before the line | 0 (0) | 2 | original: fixed 5 mm approach margin, forward only | |
| G02 | Grey resin | -0.16 | 2.16 | at target (within tolerance) | 2 (0) | 1 | original: fixed 5 mm approach margin, forward only | |
| G04 | Grey resin | -0.17 | 2.17 | at target (within tolerance) | 2 (0) | 1 | original: fixed 5 mm approach margin, forward only | |
| G06 | Grey resin | +1.22 | 0.78 | past target, before the line | 1 (0) | 8 | original: fixed 5 mm approach margin, forward only | |
| G08 | Grey resin | +0.17 | 1.83 | at target (within tolerance) | 1 (0) | 2 | original: fixed 5 mm approach margin, forward only | |
| A01 | Flexible 80A | +0.93 | 1.07 | past target, before the line | 1 (0) | 1 | original: fixed 5 mm approach margin, forward only | |
| A03 | Flexible 80A | +0.83 | 1.17 | past target, before the line | 1 (0) | 1 | original: fixed 5 mm approach margin, forward only | |
| A05 | Flexible 80A | +0.06 | 1.94 | at target (within tolerance) | 1 (0) | 1 | original: fixed 5 mm approach margin, forward only | |
| A06 | Flexible 80A | +0.05 | 1.95 | at target (within tolerance) | 7 (1) | 1 | approach margin 4% + learnt gain, reverse back-off | |
| B01 | Flexible 50A | -5.58 | 7.58 | short of target | 2 (0) | 5 | approach margin 4% + learnt gain, reverse back-off | |
| B03 | Flexible 50A | +0.17 | 1.83 | at target (within tolerance) | 2 (0) | 1 | original: fixed 5 mm approach margin, forward only | |
| B05 | Flexible 50A | +0.61 | 1.39 | past target, before the line | 8 (1) | 2 | approach margin 4% + learnt gain, reverse back-off | |
| B07 | Flexible 50A | +0.09 | 1.91 | at target (within tolerance) | 5 (0) | 1 | approach margin 4% + learnt gain, reverse back-off | |

20 pads: 12 within ±0.5 mm of the target, 20 stopped before the stop line. Final position mean +0.08 mm, SD 1.41 mm, range -5.58 to +1.26 mm.

Label corrections: B05: typed as B01; operator: this was B05.

Operator observation reported on 26 November 2026: real-life distances/differences were in the range 1.2–3.1 mm. It has not yet been established whether this describes the physical gap before the stop line or the difference from the camera estimate. Individual ruler readings were not supplied, so `ruler_gap_before_line_mm` remains blank. This reported range is not a per-pad measurement dataset and is not used to calculate accuracy statistics.
