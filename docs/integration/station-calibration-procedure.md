# Bench calibration and positioning pilot — printable procedure

> Shorter, mostly automatic route: [quick-calibration.md](quick-calibration.md). This page is the full manual version.

For the conveyor station with the camera mount lowered to 35 cm. Do the whole procedure **separately for each camera/stream** (USB webcam, or phone over Wi-Fi at its stream size, normally 960 × 1280). Moving the mount, zoom, crop, resolution or camera invalidates the mapping. Background: [station-trials.md](station-trials.md).

Write everything on the record sheet (end of this page) as you go. Do not fill blanks from memory or nominal values. Keep failed attempts.

## Tools

| Tool | Use | Write down |
| --- | --- | --- |
| Steel rule 300 mm, 0.5 mm graduations | Target positions, belt travel | Make/length, resolution |
| Digital caliper 150 mm (0.01 mm display) | Short distances, target spacing, pad heights, clearance mark | Resolution; zero it before each use |
| Engineer's square (≥ 50 mm blade) | Square edge against pad front face / belt mark | — |
| Printed X-corner targets: [calibration_targets_A4.pdf](calibration_targets_A4.pdf) (print at 100%) glued to stiff flat card | Camera fit and check points | Printed 100 mm bar measured length |
| Spacer blocks (equal height ≈ pad top height) | Raise the target card to the pad inspection plane | Spacer height (caliper) |
| Fine pen, masking tape | Belt marks, stop-line marks | — |
| Phone level app or spirit level | Camera parallel to belt | Tilt reading |

Instrument reading uncertainty to state in the report: rule ±0.5 mm (one graduation), caliper ±0.02 mm, plus how you aligned the square.

## 0. Freeze the setup

1. Fix the mount at 35 cm. Measure lens-to-belt height with the rule: ______ mm. Measure tilt: ______ °.
2. Fix lighting (torch on/off, room lights) and focus. Phone: keep the preview visible and the screen awake.
3. Studio: Control → Device connections → camera source (USB, or **Mobile camera · Wi-Fi** with phone Setup URL `http://<Mac Wi-Fi IP>:8772` and the Studio token). Connect, then note the stream pixel size shown by Studio: ______ × ______ px.
4. Record the TB6600 DIP switch settings (microstep, current) and the belt load used for testing. Do not change them afterwards.

## 1. Camera mapping (image px → belt s, t in mm)

`s` = forward belt travel, `t` = across the belt. Choose the origin: a target on the card (for example C1), with `s` increasing in the direction the belt moves.

**Plane.** Pads stand above the belt, and at 35 cm a top edge seen from above is shifted relative to its footprint. Measure 5 pad heights with the caliper and take the median: ______ mm. Calibrate on the plane the positioning uses: put the target card on spacers of that height. Separately, record 4 extra points with the card flat on the belt (parallax check only; not used to fit).

**Acceptance limit — decide and write it down BEFORE fitting.** First estimate pixel size: hold a frame, measure the pixel distance between two targets a measured 100 mm apart → mm/px = ______. Then:

> limit = max(1.0 mm, 3 × mm/px + 0.5 mm rule uncertainty), rounded up to 0.5 mm. My limit: ______ mm.

The limit must stay fixed. If the check fails, find the cause (moved card, wrong target ID, wrong sign) and repeat the whole measurement; do not raise the limit.

**Points.**

1. Lay the card in the operating region, square to the belt edge (use the engineer's square). Tape it so it cannot move.
2. Choose **9 fit points** (corners, edge midpoints and centre of the region pads will occupy) and **8 different check points** in between them. Write their target IDs in the table before measuring.
3. Measure each point's `s` and `t` from the origin with the rule (caliper for < 150 mm). **Measure every coordinate twice**, independently (re-zero, re-read). If the two readings differ by more than 0.5 mm, measure a third time and investigate. Record the mean.
4. Studio → **Capture & hold** with the card in view. The held frame is saved as `outputs/studio/runs/<run id>/source.png`.
5. Pick pixel centres (click in the order of your table; each click is refined to the X-corner):

```bash
.venv/bin/python scripts/station/pick_points.py outputs/studio/runs/<run id>/source.png --calibration-id phone-35cm-<date> --output outputs/station/mapping_points.json
```

6. In that JSON, copy each point's `image_xy_px` and your measured `[s, t]` into `fit` or `check` (same order in both arrays). Fill `plane_description` (camera, height, plane height, date).
7. Studio → Calibration → **1. Fit camera mapping**: paste the JSON, enter **your pre-chosen limit**, then **Fit & check mapping**. Record the reported check max and RMS error. Rejected fits are recorded too.
8. Parallax check: hold a frame with the card flat on the belt; project the 4 belt-level points with the fitted mapping (in the report, the difference shows how much a pad's height shifts its apparent position).

## 2. Belt scale (pulses per mm)

The existing move tool needs a scale before it moves, so use the bounded commissioning tool. It sends an exact pulse count through the same ACK/DONE/heartbeat protocol and logs it to `outputs/station/belt_scale_log.csv`. Ctrl-C stops the belt. Preview first (no `--execute`), then add `--execute --port <port>`.

1. **Direction check:** put a tape mark on the belt, run `--pulses 400 --role direction_check` and confirm the belt moves in +s. Measure the travel roughly. Rough pulses/mm = 400 / travel.
2. **Fit:** choose 3 pulse counts that give about ¼, ½ and the full positioning travel (for example 40, 80 and 160 mm at the rough scale). Run **each 3 times** (9 runs):

```bash
.venv/bin/python scripts/station/pulse_test.py --pulses <N> --role fit --execute --port <port>
```

   Before each run, put a fine pen mark on the belt next to a fixed rule taped along the frame rail. Afterwards read where the mark has moved to. travel = reading after − reading before. Use the same speed (`--rate`) you will use for positioning, with the belt carrying a pad.
3. Type each measured travel into `actual_mm` in the log (also `measured_on` = belt mark / specimen, and `instrument`). Studio → Calibration → **2. Calibrate pulses per millimetre**: enter the fit samples as `[{"pulses": N, "actual_mm": D}, ...]`. Studio uses total pulses / total mm.
4. **Validation (not used for fitting):** 3 *different* pulse counts × 2 runs = 6 runs with `--role validation`. Measure on a **pad on the belt**, using the square against its front face, not only the belt mark (this reveals slip). The analysis reports measured − predicted travel.

## 3. Stop line

1. Put two fine marks on the two fixed side rails (not on the belt), across the belt, at the intended stop position. Hold a frame and click the two marks in Studio (Calibration → stop line).
2. **Tolerance** ≥ the larger of: belt validation max |error| over a typical approach distance, 2 × pulse resolution (2 / pulses-per-mm), and 0.5 mm reading uncertainty. My tolerance: ______ mm.
3. **Clearance** must exceed camera check max error + tolerance (Studio enforces this); add 1 mm margin. My clearance: ______ mm.
4. Mark the physical **target line** = stop line minus clearance on the rail rule. Stop errors are measured from this target, so its position must be measured with the caliper.

## 4. Positioning pilot (40 scored trials)

Run sheet: [positioning_pilot_run_sheet.csv](positioning_pilot_run_sheet.csv) (random order, seed 20261125): 10 original designs P01–P10 at placements A/B/C (30 runs) + 2 textured specimens (TEX1, TEX2) at placements A–E (10 runs). Placements D and E are near the belt edges. Write each specimen's material and copy ID on the sheet.

**Freeze for the session:** camera and stream size, lighting, models, confidence 0.75, segmentation/PatchCore thresholds, mapping, belt scale, approach speed, clearance and tolerance. Start a new Studio session ID (for example `pilot-35cm-<date>`). If anything changes, start a new session; never pool.

Per run, in sheet order:

1. Belt stopped. Place the specimen at its placement (A/B/C), long axis as described. **Capture & hold**.
2. Trials tab → **Start trial from held frame**. Write on the sheet: detected pads, and how many detections correctly match the pad.
3. Control → **Position at line**. Keep a hand near Stop. Do not chain runs automatically.
4. Measure the stop error independently: stand the engineer's square on the belt against the pad's most downstream face and read it on the rail rule. Error = reading − target reading, **+ beyond target, − short**, to 0.5 mm. If the move failed or stopped early, still measure where it stopped, and note why.
5. Trials tab → enter session, specimen ID, expected 1, matched count, mask review, motion outcome (success/failed), stop error and notes (`run=NN; placement=X; ...`) → **Record this trial**. Copy the Studio trial ID onto the sheet.
6. Never repeat a run to "fix" a bad result; the failed run stays and the next run is the next line.

Optional, if time allows: 5 empty-belt and 5 non-target-object holds (detection false positives only).

## 5. Analysis

Export the Trials CSV from Studio and the station configuration (Calibration → Export), then:

```bash
.venv/bin/python scripts/station/analyse_station_trials.py --trials <trials.csv> --plan docs/integration/positioning_pilot_run_sheet.csv --belt-log outputs/station/belt_scale_log.csv --config <exported config.json> --session <session id> --output results/station_trials_<date>
```

It reports detection TP/FP/FN with Wilson 95% intervals, motion successes/attempts, signed bias (95% t-interval), MAE, RMSE, sample SD, max |error| and n for stop error, belt validation errors and camera check max/RMS, plus a stop-error plot.

**What 40 runs can claim:** feasibility and failure modes of this bench, with this camera, specimens and settings in one session, with a bias interval roughly ±(2 × SD / √40) ≈ ±0.32 SD wide. They cannot establish long-term repeatability, other loads/speeds/mounts, specimen-independent accuracy (runs of one specimen are repeated measures) or industrial capability.

## Record sheet

| Item | Value |
| --- | --- |
| Date / operator / camera + stream size | |
| Mount height / tilt / lighting | |
| Pad median height / spacer height | |
| Printed 100 mm bar measured | |
| mm/px estimate / **acceptance limit (before fit)** | |
| Mapping check max / RMS (mm), accepted? | |
| DIP switches / load / rate | |
| Fit pulses/mm (n runs) | |
| Validation max \|error\| (mm, n) | |
| Tolerance / clearance (mm) | |
| Session ID / run-sheet seed | |

| Point ID | Role (fit/check) | s reading 1 | s reading 2 | t reading 1 | t reading 2 | Mean s, t |
| --- | --- | --- | --- | --- | --- | --- |
| | | | | | | |
