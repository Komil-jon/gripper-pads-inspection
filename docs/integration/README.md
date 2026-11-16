# Camera → conveyor → laser scanning

For the unified local web interface, start **`Start_studio.command`**.
The [Inspection Studio guide](studio.md) covers camera capture, conveyor controls,
scan imports, 3D/profile views, analysis and saved runs.

Working software foundation added on 13 November 2026. The current milestone is
**stationary camera capture → pad geometry → finite motion plan → simulated scan
data**. Bounded live conveyor moves are available separately after calibration
and uploading the new firmware. A live scanCONTROL SDK driver is not implemented;
the integrated scan workflow never sends hardware commands.

## Where things belong

| Folder | Purpose |
| --- | --- |
| `src/gripper_cv/` | Existing detector, body/contact segmentation and damage models |
| `src/gripper_station/` | Camera calibration, physical scan planning, serial conveyor transport and simulated acquisition |
| `scripts/station/` | Small command-line entry points for the station |
| `configs/station/` | Station geometry and motion configuration; committed example is unmeasured |
| `firmware/conveyor/` | Arduino Uno bounded-move sketch for D5/D6 and TB6600 |
| `examples/station/` | Synthetic records and calibration file format |
| `outputs/station/` | Local plans, exact source frames and scan runs; ignored by Git |
| `docs/integration/` | Setup, coordinate conventions and scanner integration evidence |

The existing training, Android collection and inspection APIs retain their paths.
The inspection JSON remains in image pixels; a **separate plan** carries physical
coordinates so an uncalibrated detection is never advertised as a machine pose.

## Fixed provisional station

Use a fixed camera and fixed laser line until the top platform is ready. Define
`s` in millimetres along **forward belt travel**, and `t` across the belt. For the
example only, camera pixel `(640,360)` maps to `(s,t)=(0,0)` and the laser line is
`s=100 mm`, to the camera's right. The 100 mm is a configurable provisional
camera-reference-to-laser distance, not a measurement or a universal pad placement.

```mermaid
flowchart LR
    A[Stationary camera frame] --> B[Detect and segment one full pad]
    B --> C[Map silhouette to belt millimetres]
    C --> D[Fast approach to calibrated stop line]
    D --> E[Arm acquisition and confirm ready]
    E --> F[Accelerate before pad enters line]
    F --> G[Slow scan across full pad length]
    G --> H[Clear trailing edge and decelerate]
    H --> I[Save profiles and motion provenance]
```

The diagram is the intended physical sequence. The provided simulator exercises
it with synthetic profiles; live conveyor commissioning is a separate command.

For rightward motion, **rightmost is leading; leftmost is trailing**. The plan
records the requested image-leftmost point too. It maps the entire segmented pad
body into `(s,t)`, then takes its physical minimum/maximum `s`. This also works if
the camera is rotated; image width alone is not the beltwise length. Pixel-cell
boundaries are included. Contact-surface length alone would risk missing pad ends.

The Studio supports a calibrated stop line selected from two visible belt-side
marks, with a clearance before that line. Hardware positioning uses bounded fast
approach, then smaller camera-checked corrections; see the
[stop-line workflow](studio.md#02--position-and-move). The two marks require the
existing measured plane mapping and belt pulses/mm. Without a stop line, the CLI
example places the leading edge upstream by the edge margin plus acceleration
distance. The scan move includes pad length, margins and acceleration
and deceleration clearances. The same slower belt speed applies throughout the
measurement window. The laser returns successive transverse X/Z profiles; moving
the object supplies the other spatial dimension.

## Run the complete dry run now

From the repository root, using the existing environment:

```bash
.venv/bin/python scripts/station/plan_scan.py \
  --record examples/station/single_pad.json \
  --output outputs/station/demo-plan.json
.venv/bin/python scripts/station/simulate_scan.py \
  --plan outputs/station/demo-plan.json \
  --output outputs/station/demo-scan-001
```

Use a new output directory for each simulated run. The synthetic example gives
a 16 mm pad, 108.8 mm positioning move and 22.6 mm scan move at 5 mm/s. At an
assumed 100 profiles/s the nominal constant-speed pitch is 0.05 mm. These are
example calculations, **not measured accuracy or confirmed scanner settings**.

Each run saves:

- `manifest.json`: plan, configuration snapshot, state sequence and explicit simulation status.
- `profiles.jsonl`: ordered synthetic profiles, timestamps, ideal belt travel and validity flags.
- `points.csv`: long-form profile samples for plotting and inspection.

The synthetic surface is an illustrative 3 mm slab, not a reconstruction from
the camera or a measurement of pad height. Acceleration profiles are preserved;
`inside_scan_window` selects the steady-speed region.

## Connect the existing camera pipeline

Keep the pad and belt stationary while capturing. Raw image resolution and
orientation must match the mapping; mirrored webcam previews must not be used as
calibration coordinates.

```bash
.venv/bin/python scripts/station/plan_scan.py --camera 0 \
  --config configs/station/measured.local.json \
  --output outputs/station/camera-plan.json
# Or use a saved photo:
.venv/bin/python scripts/station/plan_scan.py --image photo.png \
  --config configs/station/measured.local.json \
  --output outputs/station/photo-plan.json
# Or reuse JSON saved by the existing webcam/still-image/API interfaces:
.venv/bin/python scripts/station/plan_scan.py --record outputs/inspection.json \
  --config configs/station/measured.local.json
```

Camera capture shows the frame for Space-to-capture. The script saves the exact
source image and inspection record alongside the plan. It uses the active models
and supports `--model-dir`, `--conf` and `--device`. Stage 3 damage scoring is not
needed to plan travel. The plan rejects multiple/no pads, low detection scores,
empty body masks, clipped silhouettes, mismatched resolution, invalid calibration
regions, pads wider than the configured laser line, downstream starts and travel
limit violations. The current scope is one fully visible pad at a time; the
conveyor cannot fix cross-belt misalignment or pad rotation.

## Measure the camera mapping

1. Fix camera pose, focus, resolution, lighting and the inspection plane. A
   homography is only valid at that plane; a belt-plane calibration may be wrong
   for the pad top. Lens distortion and different pad heights can invalidate it.
2. Record at least four well-spread non-collinear pixel points with measured
   `(s,t)` millimetre coordinates, and at least four **different check points**.
   Cover the intended placement region. Set `valid_roi_xyxy_px` to a region you
   have actually checked, rather than extrapolating to the whole image.
3. Copy the format in `examples/station/calibration_points.example.json`, replace
   its illustrative values, and record the camera/height details and session ID.
4. Fit and verify against a limit chosen for the experiment:

```bash
.venv/bin/python scripts/station/calibrate_camera.py \
  --points outputs/station/measured-points.json \
  --config configs/station/fixed.example.json \
  --max-error-mm 0.5 \
  --output configs/station/measured.local.json
```

The 0.5 mm limit is an example acceptance threshold, not an achieved capability.
The script reports independent maximum and RMS error; it does not certify the
measurements supplied. Recheck at withheld physical positions. Set the measured
laser-line `s` and usable transverse interval in the config. Do not assume the
model's `/100` range means 100 mm is usable at every height. Recalibrate after
moving the camera, scanner or platform, changing focus or changing object plane.

## Commission bounded conveyor motion

The prior ChatGPT conversation, **Conveyor Belt Recommendation**, records the
owner confirming `TEST`, `RUN 200` and `RUN 400` worked. Those rates are pulses/s,
not mm/s; no measured belt displacement was supplied. The following new protocol
is incompatible with that diagnostic sketch.

1. Use the working diagnostic sketch to measure unloaded belt travel over a
   settled interval at `RUN 200` and `RUN 400`; repeat each at least three times.
   `pulses_per_mm = pulse_rate × measured_time / measured_distance`. Account for
   the gearbox and pulley through this physical measurement. Check agreement
   between speeds and repeat with representative pad load.
2. Copy `fixed.example.json` to a local configuration, enter the measured
   `pulses_per_mm`, acceleration, allowed speed and travel budget. Only set
   `conveyor.calibrated=true` after checking measured forward travel and direction.
   Any driver microstep change requires a new calibration.
3. Save a copy of the working diagnostic sketch, then upload
   `firmware/conveyor/conveyor.ino` with Arduino IDE, board **Arduino Uno**. It uses
   D5 active-low step pulses, D6 HIGH forward, and leaves ENA untouched. Confirm
   that D6 HIGH actually corresponds to `+s` before placing a pad.
4. Install the optional serial dependency and preview a short move:

```bash
.venv/bin/python -m pip install -r requirements-station.txt
.venv/bin/python scripts/station/move_conveyor.py \
  --config configs/station/measured.local.json --distance-mm 10 --speed-mm-s 2
# Sends the one move only when explicitly requested; substitute the actual port:
.venv/bin/python scripts/station/move_conveyor.py \
  --config configs/station/measured.local.json --distance-mm 10 --speed-mm-s 2 \
  --port /dev/cu.usbmodemYOUR_PORT --execute
```

Serial Monitor must be closed while Python owns the port. Measure multiple short
moves, then the planned positioning distance; record errors, speed ripple and
repeatability rather than claiming a perfect position. These are forward-only
relative moves with no homing or encoder feedback. Set travel budget from the
actual clear belt length. A software stop ends pulses, not motor power; retain
access to the existing physical power stop and keep the drive clear.

Protocol at 115200 baud, newline terminated:

| Request | Response |
| --- | --- |
| `HELLO` | `STATION 1 IDLE` or `STATION 1 BUSY` |
| `MOVE abc12345 400 80 400` | `ACK abc12345`, then `DONE abc12345 400` |
| `PING` every 200 ms during a move | Refreshes 1.5 s watchdog, no response |
| `STOP` | `STOPPED <id> <emitted>` |

`MOVE` values are ID, pulse count, maximum pulses/s and acceleration in pulses/s².
Limits: 1–1,000,000 pulses, 1–2,000 pulses/s, 1–20,000 pulses/s². Moves start/end at
rest with a discrete symmetric ramp. Lost heartbeat, buffer overflow or malformed
input aborts motion; duplicate last ID is rejected. Python verifies the handshake,
ACK within one second, matching count and completion deadline; it never retries a move automatically.
The idle boot banner is `BOOT STATION 1` so a reset during motion is a fault.

The prototype uses software pulse timing: serial handling/CPU work introduce
jitter. `DONE` confirms emitted pulses only. It does not prove the motor moved or
the pad did not slip. Before real scanning, measure velocity and surface stability;
if inadequate, use timer-based pulse generation and/or encoder feedback. Do not
use the simulator's ideal time-to-distance mapping as measured feedback.

## Finish the live scanner integration

See [scanCONTROL 2700/100 evidence and driver checklist](scancontrol-2700.md).
The missing concrete inputs are the scanner's exact interface/option, working
host OS/driver and the matching SDK headers/examples. None can be inferred from
the model name alone. No DLL, SDK installer or sensor firmware is installed by
this change.

The future driver must discover/connect, configure and verify the actual profile
rate/exposure/trigger mode, start acquisition, confirm frames are arriving, collect
in parallel with belt motion, stop and drain the stream, preserve invalid samples
and detect dropped sequences. On any scanner/motion failure, stop the belt and
acquisition and retain a failed-run manifest. Never pair a simulated scanner with
live conveyor motion for an automatic scan.

Store original vendor profile payloads, decoded transverse X/Z values, validity
flags, device/host timestamps with their clock domains, sequence counters and
encoder positions if available. Without an encoder or verified trigger, label
along-travel coordinates as estimated. A timestamp from the laptop is not proof
of synchronisation. Validate on repeated scans of a rigid reference surface before
using the data for damage or strength claims.

## Checks

```bash
.venv/bin/python -m unittest discover -s tests -p test_station.py -v
g++ -std=c++11 -Wall -Wextra -Werror -I tests/firmware \
  tests/firmware/conveyor_harness.cpp -o /tmp/gripper-conveyor-harness
/tmp/gripper-conveyor-harness
```

The C++ harness compiles the actual sketch with a host-only Arduino shim and
checks emitted pulse counts, watchdog, STOP, duplicate IDs and malformed commands.
The sketch also compiles for `arduino:avr:uno` with the installed Arduino toolchain
(6,786 bytes program storage, 493 bytes global RAM at the initial check). Neither
check establishes electrical behaviour or timing accuracy. Physical camera
calibration, live serial moves and scanner acquisition still need lab validation.
