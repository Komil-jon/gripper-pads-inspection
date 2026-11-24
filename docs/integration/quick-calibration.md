# Quick station calibration (checkerboard, mostly software)

The short route. The software measures the camera mapping and the belt scale from a printed checkerboard, and Studio measures the stop error after every run. A ruler is still used for one reading of the print scale, two belt checks and every 4th stop. Those are the independent checks that make the camera numbers trustworthy. The full manual procedure remains in [station-calibration-procedure.md](station-calibration-procedure.md).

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

## 3. Belt scale (10 min)

Plug in the Arduino and find its port with `ls /dev/cu.usbmodem*`. Leave the board on the belt near the start of the view. Then:

```bash
.venv/bin/python scripts/station/auto_calibrate.py --measured-bar-mm 100.0 --travel down belt --port /dev/cu.usbmodemXXXX
```

The script:
- moves 400 pulses to estimate the scale, then runs 15 / 30 / 45 mm moves three times each, measuring every move with the camera;
- sends the fitted pulses/mm to Studio;
- asks for **two ruler checks**: put a pad on the belt, hold the square against its front face, and type the rule reading before and after each move.

If the board leaves the view, it asks you to move it back. The ruler check errors are your **belt accuracy**.

## 4. Stop line (2 min)

In Studio, hold a frame and click two marks across the belt where pads should stop. Use clearance = camera check max + 1 mm, and tolerance = 0.5 mm, or the larger belt ruler error if that is bigger.

## 5. The 40 runs

Follow [positioning_pilot_run_sheet.csv](positioning_pilot_run_sheet.csv). Each run: place the specimen → **Capture & hold** → **Start trial from held frame** → **Position at line** → **Record this trial**. Studio stores the camera's signed stop error automatically. On rows marked **ruler_check = YES** (10 runs), also measure the stop error with the square and rule (+ past the target, − short) and type it in. Failed runs are recorded too.

## 6. Results

Export the Trials CSV and the configuration from Studio, then:

```bash
.venv/bin/python scripts/station/analyse_station_trials.py --trials station-trials.csv --plan docs/integration/positioning_pilot_run_sheet.csv --calibration outputs/station/calibration/* --output results/station_trials_<date>
```

You get the camera check error, belt scale with its ruler errors, detection TP/FP/FN, motion success rate, and stop error (bias, MAE, RMSE, SD, worst case) from the camera on all runs, plus how far the camera disagrees with the ruler on the 10 spot checks.
