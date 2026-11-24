# Gripper Inspection Studio

A local web dashboard for the camera → conveyor → scan → review workflow. Its
solid charcoal surfaces and gold controls use the Plans palette. Control,
Scan & results, Saved runs and Calibration are separate tabs; manual movement,
device connections and advanced settings stay collapsed until needed. Selected
Font Awesome Free 6.7.2 icons are bundled locally with their licence under
`web/studio/vendor/fontawesome/`. The page loads no external assets.

## Phone camera and station trials — 24 November 2026

The camera source selector now supports USB/laptop cameras and the Android app
over private Wi-Fi. The phone receiver uses a separate authenticated camera-only
port; station motion controls remain local. Trials & evaluation records initial
held-frame evidence, final observations, operator-reviewed detection counts and
independent displacement/stop errors, with CSV export. Calibration includes
independent-point camera fitting and measured pulse/displacement samples.

See [connection, calibration and the proposed 36-run protocol](station-trials.md).
Install Gripper Field Test 0.5.0 for the dedicated fresh-frame streaming mode.
Existing app versions do not implement this mode. Physical Wi-Fi and conveyor
accuracy remain to be validated in the lab.

## Start

Double-click **`Start_studio.command`**, or run:

```bash
.venv/bin/python scripts/station/studio_server.py --open
# http://127.0.0.1:8771
```

If setting up a new environment, install `requirements-studio.txt` and install
the trained model weights as described in the project README. The server can
start without loading the models: vision loads on the first inspection. The
Arduino dependency is `pyserial`, already listed in `requirements-station.txt`.

Options: `--port 8771`, `--config configs/station/measured.local.json`,
`--output outputs/studio`. A saved UI configuration in the output directory is
reused on restart unless `--config` explicitly selects another file.

The server binds only to loopback on the same laptop as the camera and Arduino.
It always starts in **Simulation** mode, with no device opened. Hosting this
hardware-control process on a static website or Cloudflare Worker would not
give it access to the laptop's USB devices.

## 01 · Observe

**Use sample** runs the existing `InspectionPipeline` on the sample image
with the active trained detector, U-Net and, when available, PatchCore damage
model. This is real model inference on a dataset image. The plan it produces uses
an explicitly illustrative, unmeasured camera mapping; it cannot actuate hardware.
The laser profiles generated later in a preview are synthetic.

**Open photo** accepts an upright JPEG or PNG, up to 16 megapixels/25 MB. EXIF
orientation is applied before inference. **Connect camera** opens the server
laptop's camera; select its index and optional continuous detection under Device connections.
Grant camera permission to the terminal/Python host if the operating system asks.
The default index is 0. The camera is requested at the configured resolution;
actual frames must still match calibration before a valid motion plan is made.

Continuous detection refreshes as inference finishes; it is not a promised video
frame rate. **Capture & hold** stops automatic inference updates and freezes the
exact source used for positioning. The Detection/Source switch views the overlay
or the matching source frame. A disconnected camera is labelled offline.

The save icon stores a vision-only observation: source PNG, overlay JPEG, full
inspection JSON, manifest and current plan if one exists. The **Export**
button then downloads that run's ZIP. Source frames and coordinate records stay
together. Scores are model scores, not calibrated probabilities or strength.

## 02 · Position and move

In **Calibration**, import the measured camera-plane mapping and conveyor
pulses/mm. Two side marks locate a stop line within that mapping; they cannot
establish perspective, scale or motor displacement by themselves.

1. Fix the camera and make a mark on each side of the belt, across its direction
   of travel. Keep both marks visible and leave sufficient distance before the
   laser for acceleration to the slower scan speed.
2. **Capture & hold** with the belt stationary, open Calibration and click the
   two marks on the held source image. Enter stop clearance and tolerance, then
   **Save stop line**. The leading edge targets the line minus the clearance.
   Marks must agree along the travel axis, span the pad across the belt and
   lie in the calibrated image. Changing the mapping invalidates the line.
3. Capture the pad again. For hardware, upload `firmware/conveyor/conveyor.ino`,
   close Serial Monitor, select **Hardware** and connect the Arduino under
   Device connections. A verified versioned 115200-baud handshake is required.
4. **Position at line** requires measured camera, belt and stop-line calibration,
   a connected camera, and a held camera capture less than 30 seconds old.
   Sample images, uploaded photos and saved runs cannot move physical hardware.
5. Positioning checks a fresh frame before moving. Far from the target, it uses
   the faster approach speed, leaving a verification window (default 5 mm). Near
   the target it makes smaller moves at the fine speed (default 2 mm/s), settles
   and checks another fresh camera frame after every completed move. It stops
   when the leading edge is within tolerance, before the physical line.
6. The scan plan includes acceleration run-in before the measurement window,
   full detected pad length, margins and deceleration clearance. The slower
   scan speed remains constant through the measurement window. A stop line too
   close to the laser is rejected. Live scanner acquisition remains gated below.

Approach pulse counts round down to avoid commanding travel beyond the target.
Lost detection, no fresh frame, no visual progress, an overshoot or the correction
limit stops positioning and invalidates its plan. No move is automatically retried.
Clearance must exceed the camera check error, tolerance and one-pulse resolution.
Physical no-crossing accuracy still depends on measured repeatability, camera
latency, segmentation error, belt slip and stopping behaviour: verify these under
load and choose the clearance accordingly. This is not a physical hard stop.

Simulation previews the sequence without opening the Arduino, with accelerated
animation timing. **Position at line**, then **Start scan preview**, skips the
already completed approach. **Run cycle preview** performs both steps. Sample
calibration is explicitly unmeasured. The hardware has no encoder/homing feedback;
ACK/DONE confirms emitted pulse count, not actual specimen travel. Hardware
progress is an elapsed-time estimate. Manual movement is available in its
collapsed panel; backend travel, speed, pulse-rate and acceleration limits apply.

**Stop** immediately requests pulse stop and cancels queued/current work;
the server remains responsive while a job is running. It also stops camera
acquisition. The firmware heartbeat watchdog remains active during a live move.
A serial failure clears the connection and makes position unknown; no command is
automatically retried. Software stop does not remove motor power.

One long operation owns the station at a time. Mode/config changes and competing
commands are rejected while it is busy. Loading a saved run invalidates any
motion plan. Restarting the server never restores a live device connection.

## 03 · Scan and visualise

**Run cycle preview** simulates positioning and scanning, saves ordered
profiles and produces analysis and a downloadable bundle. It works in Simulation
mode only. Its synthetic slab height is an illustration, not a camera-derived
height or scanner measurement.

**Import profiles** accepts normalised JSON, JSONL or long-form CSV. The original
uploaded bytes are retained in the run. JSON example:

```json
{
  "profiles": [
    {
      "sequence": 0,
      "time_s": 0.0,
      "belt_travel_mm": 0.0,
      "position_source": "encoder",
      "t_mm": [-1.0, 0.0, 1.0],
      "z_mm": [2.1, null, 2.2],
      "valid": [true, false, true],
      "inside_scan_window": true
    }
  ]
}
```

A JSONL stream contains one profile object per line. At least three valid samples
are needed for analysis. Sequence numbers must increase. A CSV has one point per
row, with `sequence,t_mm,z_mm` and optional `valid,time_s,belt_travel_mm`. Values
for belt travel must agree within one profile. The simulator's CSV is also
supported and remains marked synthetic.

`t_mm` is transverse position and `z_mm` is scanner height in millimetres. Do not
pass pixel units, metres or vendor raw integers as millimetres. Invalid heights
may be null when `valid=false`. Arrays must align; valid samples must be finite.
Import is limited to 25 MB and one million samples. Adapt the actual vendor export
to this documented schema; arbitrary proprietary CSV layouts are not guessed.

The 3D view supports drag-to-orbit and scroll-to-zoom. Height is visually scaled
for readability, with that scaling labelled. Height map and individual profile
views show the same data; use the profile slider to inspect a line. Structured
downsampling bounds browser rendering while the stored stream remains complete.
When longitudinal positions are absent, the viewer labels that axis as profile
index and does not calculate a physical best-fit-plane RMS.

**Direct scanCONTROL acquisition is still unavailable.** The UI reports the SDK
as unconnected and disables automatic scanning in Hardware mode. Identify the
physical interface and obtain its working matching SDK example before adding a
live acquisition adapter. See [model-specific evidence](scancontrol-2700.md).
Imported data is labelled provenance-unverified, and is not automatically
registered/fused with whichever camera image is on screen.

## 04 · Understand and export

Analysis reports median height, p95−p5 height spread, RMS residual to a best-fit
plane when two physical coordinates are available, valid-sample percentage,
profile count and missing sequences. Invalid samples and out-of-window profiles
are excluded from the corresponding geometry calculation, but retained in files.
Data quality covers valid samples in the scan window. Missing sequence checks
cover the full imported stream.

For a simulated cycle, geometry statistics use the pad's camera-derived bounding
envelope in the illustrative plan rather than mixing the whole background into
the pad-height result. Imported scans use their full scan window; no camera ROI
registration is assumed. These are descriptive geometry/data-quality metrics,
not validated roughness parameters, crack severity, pass/fail thresholds or
holding-strength predictions. PatchCore results remain a separate camera-surface
assessment with the existing project's validation limits.

Runs are persisted under `outputs/studio/runs/<id>/`. Recent inspections can be
reopened after restart. **Export** includes the run manifest,
raw normalised profiles/CSV when generated, analysis, and source/overlay/vision
record/plan when that run actually has them. Import-only runs do not attach an
unrelated camera image. Failed or stopped work never appears as a completed scan.
Runtime files, photos and local configuration are ignored by Git.

## Implementation and checks

- `web/studio/`: buildless HTML, readable CSS and plain JavaScript; no CDN/build step.
- `src/gripper_station/studio.py`: device ownership, background actions, camera and run persistence.
- `src/gripper_station/httpd.py`: loopback-only routes, bounded uploads and downloads, per-session command token, strict Host/Origin checks, CSP and no CORS.
- `src/gripper_station/surface.py`: normalised import, sample validity, geometry and quality analysis.
- `scripts/station/studio_server.py`: entry point; the existing CLI/API remain available.

```bash
TMPDIR=/private/tmp .venv/bin/python -m unittest discover -s tests -v
node --check web/studio/app.js
```

Tests exercise real local HTTP requests with test devices, command races and stop
requests, exact-frame stop-line registration, mapping changes, pulse rounding,
steady-speed run-in, camera feedback and failed verification, original-source bundles,
profile import/quality calculations and spatial downsampling. The browser was
also checked with the installed v3 models and a complete simulated scan. A
physical camera, Arduino movement and scanCONTROL acquisition still require lab
validation. No physical hardware was moved during development.
