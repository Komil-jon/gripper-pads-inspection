# Station session, 26 November 2026: raw data

Copied from `outputs/studio/` (which git ignores) so the session survives on GitHub.

| Path | What it is |
| --- | --- |
| `raw/trials/*.json` | Every trial Studio recorded on 26 Nov (41): pad name, outcome, camera stop error, every move (approach, corrections, reverses: gap before, command, pulses, speed, time, camera-measured travel), timing, detection score, model version. |
| `raw/runs/<id>/` | The inspection record (`inspection.json`), manifest and overlay of each frame a trial refers to (start frame and frame after the last move). |
| `raw/calibration_history.jsonl` | Every camera calibration, belt calibration and ruler check, appended by Studio (11 camera, 10 belt, 0 ruler). |
| `raw/station.local.json` | The station settings at the end of the day (after the 10 recalibrations). |
| `raw/studio.log` | Studio's warnings and errors log for the day. |

Derived results: `results/station_positioning_2026-11-26/` (20-pad positioning table) and
`results/calibration_repeatability_2026-11-26/` (10 calibrations).

**Limitation.** Trials recorded on 26 Nov store a fingerprint (`config_sha256`) of the station
settings, not the settings. The positioning table was computed at 13:51-14:07 from the live
settings, before the first recalibration (15:53); re-measuring the completed runs reproduced
Studio's live values exactly (largest difference 0.000 mm), which would not happen with
different settings. After the recalibrations the re-measurement cannot be repeated from these
files, and `scripts/station/recover_final_positions.py` refuses to try. From the evening of
26 Nov every trial stores its full settings (`station_config`) and every calibration-history
entry stores the camera mapping, so later sessions can always be re-measured.

**Ruler readings.** The per-pad ruler readings of the stop gaps were not recorded: the
`ruler_gap_before_line_mm` column of `results/station_positioning_2026-11-26/ruler_gaps.csv` is
empty. The operator described the real gaps as about 0.5-2.5 mm before the line (in
conversation); a separate note in that folder gives 1.2-3.1 mm. A list pasted as ruler values
was identical to the camera column and was not used.
