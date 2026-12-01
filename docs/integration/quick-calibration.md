# Quick station calibration (checkerboard, mostly software)

The short route. The software measures the camera mapping and the belt scale from a printed checkerboard, and Studio measures the stop error after every run. A ruler is still used for one reading of the print scale, two belt checks and every 4th stop. Those are the independent checks that make the camera numbers trustworthy. The full manual procedure remains in [station-calibration-procedure.md](station-calibration-procedure.md).

![How the station turns camera pixels into motor pulses](positioning_flow.png)

*Figure: calibration (A) and the per-pad positioning loop (B), with this station's values. Regenerate with `python scripts/plot_positioning_flow.py`.*

## You need

- [calibration_checkerboard_A4.pdf](calibration_checkerboard_A4.pdf), printed at **100% / actual size** and glued flat to stiff card (10 × 8 squares of 18 mm).
- A steel rule and an engineer's square. Optionally, spacers about the height of a pad.
- Studio running (`Start_studio.command`), with the camera connected and streaming. Keep the Arduino **disconnected in Studio** during step 3.

## 0. Connect the phone camera

Phone app: **Gripper Field Test 0.5.1** (`outputs/Gripper_Field_Test_0.5.1_Offline_40.apk`, the app used for the field photos; it has the station stream).

1. Double-click `Start_studio.command`. As soon as it starts, the Terminal prints the **Mac server URL** (for example `http://172.22.99.51:8772`) and the **Pairing token** for the app's *Setup & pads* tab.
2. Studio → Control → Device connections → **Mobile camera · Wi-Fi** → **Connect camera**. The phone receiver only listens after this.
3. App: type the URL and token → **Save & test connection** → Collect → **Start live preview** → **Start / stop station stream**. Studio shows the stream size.

The token stays the same until Studio is restarted. If the Mac's Wi-Fi address changes (another network), the URL changes too; the printout is always current.

## 1. Before anything (5 min)

1. Measure the printed 100 mm bar with the rule, for example `100.0`.
2. Choose the camera pass limit now, before fitting: **1.0 mm**.
3. Note which way the belt moves **in the camera image**: `down`, `up`, `left` or `right`.

## 2. Camera (2 min)

**Easiest: the Studio button.** Studio → **Capture & hold** with the board in view → Calibration → *Auto-calibrate camera (checkerboard)*. Enter the measured bar length, the direction the belt moves in the picture and the pass limit (decided beforehand), then click **Auto-calibrate camera**. It shows the check error (max and RMS). Do this again whenever the camera, mount, zoom or stream size changes. A new mapping clears the stop line, so set that again afterwards.

The same thing from Terminal:

Lay the board flat on the belt in the middle of the view, on spacers at pad height if you have them. All of it must be visible, with no glare. Then:

```bash
.venv/bin/python scripts/station/auto_calibrate.py --measured-bar-mm 100.0 --travel down camera --limit-mm 1.0 --calibration-id phone-35cm --plane "board on belt, phone 35 cm"
```

It holds a frame, finds 63 corners, fits the mapping on 32 of them and checks it on the other 31. It prints **check max / RMS error in mm**: that is your camera accuracy. If the check fails the limit, fix the cause (board not flat, moved, glare) and repeat. Do not raise the limit.

## 3. Belt scale (10 min, in Studio)

1. Tape the checkerboard to the **belt only** (it must move with the belt), near the start of the view. Nothing should rub on the side frames.
2. Studio: top-right mode → **Hardware**, then Device connections → select the Arduino port → **Connect Arduino**.
3. Calibration → *Auto-calibrate belt* → **Measure belt with camera**. Studio moves the belt about 10 times (a 400-pulse probe, then 10 / 20 / 30 mm three times each) and measures every move from all 63 corners. If the board reaches the end of the view, it pauses: slide the board back to the start and press **Continue**. **Stop** halts the belt at any time.
4. Result: pulses/mm, the fit residual (how consistent the moves were) and run-to-run spread.
5. **Ruler check, 2–3 times:** put a pad on the belt, hold a square against its front face and note the reading on a rule fixed to the frame. Press **Move for ruler check** (50 mm), read the rule again, type the real travel in **Measured travel** and press **Save measured travel**. Studio shows each error in mm and %. These checks are your **belt accuracy**; the camera result alone is not its own proof.

Why the camera does the fit: it averages 63 corners per position, so its travel error is set mainly by how well the 100 mm bar was read (about 0.25%). A ruler read to ±0.5 mm over 50 mm is about 1%. The ruler checks show whether the camera scale really agrees with independent measurement.

The Terminal script (`auto_calibrate.py belt`) does the same if you prefer it; then leave the Arduino disconnected in Studio.

## 4. Stop line (2 min)

In Studio, hold a frame and click two marks across the belt where pads should stop. Use clearance = camera check max + 1 mm, and tolerance = 0.5 mm, or the larger belt ruler error if that is bigger.

## Paper, camera and belt do not need to be square

Three things can each sit at a small angle: the paper, the camera and the belt. The software takes out each one:

- **Paper or camera turned on the belt:** during **Belt scale** the paper moves with the belt, so its motion gives the belt's true travel direction. Studio rotates the camera mapping so *s* is exactly along travel and reports the angle (Stop-line card: "belt direction corrected x°"). Pulses per mm use the full displacement. **Run the belt scale after every camera calibration**, otherwise the correction is missing.
- **Stop line not square to travel:** every pad point is compared with the line itself, so the first point of the pad to reach the line decides the stop. A tilted line needs no extra clearance. Lines more than 15° from square are refused, because then the marks are not across the belt.
- **Camera tilted, and the pad's height:** the mapping is exact for anything flat on the belt. The pad's top edge sits above the belt, so a camera that is not straight above it sees that edge shifted away from the lens. In **Settings** enter the **camera height** (lens to belt) and the **pad thickness**. Studio then estimates where the lens is from the calibration and moves the top edge back to its true position. With the pad thickness at 0 the correction is off. Mounting the lens roughly above the stop line keeps this correction small.

The ruler check every 4th run remains the independent test of all three.

## How a pad is positioned (look-then-move)

1. **Photo 1** finds the pad anywhere in the view and gives a rough gap to the target (2 mm before the stop line).
2. **Centring move**: the belt brings the pad's leading edge directly under the lens (the lens foot point from the camera pose when the camera height is set in Settings, otherwise the image centre), never closer to the target than the stop-short margin.
3. **Photo 2**, under the lens, measures the remaining gap: least parallax and lens distortion, pad nearest the camera.
4. **One final move** covers that gap, scaled by the belt's travel ratio learnt on the centring moves. There is no further correction: a photo nearer the line would be the less reliable one. If photo 2 shows the pad already past the target, it is backed off 3 mm beyond it and the final move comes forward.
Both moves run at 10 mm/s with gentle 4 mm/s² ramps (the report's values; Studio caps the positioning speed at 10 mm/s and at 80 % of the Arduino's pulse limit, whichever is lower).

5. **Check photo** after the final move: its stop error is recorded with the trial and never used to move.

The earlier iterative mode (photograph and correct until within tolerance) stays available with `"positioning": {"method": "iterative"}`.

## Reverse, and things the station now does by itself

The conveyor firmware can run the belt backwards (upload `firmware/conveyor/conveyor.ino`; Studio checks for it on connecting). With it:

- **Belt calibration** carries the board back to the start of the view when it reaches the end, takes up the belt slack with a short unmeasured forward move, and continues. Start each run with the board at the start of the view, or the run returns it several times.
- **Positioning**: a pad that passes the target (by up to 30 mm) is backed off 3 mm beyond it and re-approached forward, so every stop ends on a forward move.
- **Quick runs**: a pad detected but partly outside the usable view is moved in (15 mm steps, at most 4) before positioning.
- **Manual control** has a Reverse button.

Every calibration (camera, belt, ruler check) is appended to `outputs/studio/calibration_history.jsonl`, and every trial stores the full station settings it ran with. Recalibrating the camera clears the stop line: mark it again before positioning.

## 5. The 40 runs

Follow [positioning_pilot_run_sheet.csv](positioning_pilot_run_sheet.csv). Each run: place the specimen → **Capture & hold** → **Start trial from held frame** → **Position at line** → **Record this trial**. Studio stores the camera's signed stop error automatically. On rows marked **ruler_check = YES** (10 runs), also measure the stop error with the square and rule (+ past the target, − short) and type it in. Failed runs are recorded too.

## 6. Results

Export the Trials CSV and the configuration from Studio, then:

```bash
.venv/bin/python scripts/station/analyse_station_trials.py --trials station-trials.csv --plan docs/integration/positioning_pilot_run_sheet.csv --calibration outputs/station/calibration/* --output results/station_trials_<date>
```

You get the camera check error, belt scale with its ruler errors, detection TP/FP/FN, motion success rate, and stop error (bias, MAE, RMSE, SD, worst case) from the camera on all runs, plus how far the camera disagrees with the ruler on the 10 spot checks.
