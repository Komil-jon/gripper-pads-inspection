# Phone camera and preliminary station trials

Implemented 24 November 2026. No physical accuracy results are claimed here.

## Connect the phone

1. Start `Start_studio.command` on the Mac. Keep the control page at `http://127.0.0.1:8771`.
2. In Control → Device connections select **Mobile camera · Wi-Fi**, then **Connect camera**. A camera-only receiver starts on port **8772**; the station control server remains loopback-only.
3. Install the updated **Gripper Field Test 0.5.0** APK. Use the same private Wi-Fi/hotspot on phone and Mac. In app Setup enter `http://<Mac Wi-Fi IPv4 address>:8772` and the token displayed by Studio. The Mac Wi-Fi address is shown in System Settings → Wi-Fi → Details → TCP/IP. If macOS asks, allow incoming connections for this local Python service. Do not expose the port to the internet.
4. Save & test connection, return to Collect and start the rear-camera preview. Tap **Start / stop station stream**. Turn off the app's ordinary Live predictions while using this mode. Keep the preview visible, prevent the phone locking, and secure the phone on the fixed mount.
5. Studio shows the stream's actual pixel size. **Capture & hold** freezes one exact frame for inspection. The receiver continues accepting fresh frames for feedback while the displayed inspection stays held. This is a lower-resolution preview stream (normally 960 × 1280 after the app's existing portrait crop), not the separate 12 MP still-camera mode.
6. To switch sources, disconnect first, choose USB / laptop webcam and reconnect. Calibrate each camera/stream separately. Changing mount, lens, zoom, resolution, crop or camera invalidates physical calibration, even if detection still looks correct.

Every accepted phone frame answers a one-use challenge issued by the Mac and is captured after a new video-frame callback on the phone. Position verification requires a request issued after the move/settling time, not merely a late-arriving old upload. Challenges expire after three seconds; stale/missing frames stop verification. This is not a hardware exposure timestamp or a measured latency guarantee: validate actual stopping performance. Stop disables further accepted phone frames until reconnection. Phone access has no conveyor/mode/configuration endpoints. Capture tokens are not the station command token.

## Calibrate before evaluating motion

**Camera mapping:** Fix the phone, focus, lighting and resolution. Define `s` in millimetres along forward belt travel and `t` across it. Use a measured grid/fixture covering the operating region, with at least four non-collinear fit points and at least four different independent check points. Calibrate on the relevant inspection plane. Different pad heights can cause parallax; verify the mapping/leading-edge error for each height and do not infer top-surface accuracy solely from a belt-plane calibration.

In Calibration → Fit camera mapping, enter measured pairs using this schema (empty lists below must be replaced with actual readings, not invented coordinates):

```json
{
  "calibration_id": "phone-fixed-01",
  "image_size_px": [960, 1280],
  "valid_roi_xyxy_px": [50, 50, 910, 1230],
  "plane_description": "Describe measured inspection plane and height",
  "fit": {"image_xy_px": [], "belt_st_mm": []},
  "check": {"image_xy_px": [], "belt_st_mm": []}
}
```

Use your actual stream dimensions/ROI. Paired arrays have the same order. Choose the maximum acceptable independent check error before fitting. The tool reports/rejects check error against that limit, stores maximum/RMS check errors and binds phone mapping to this camera identity. A new mapping clears the stop line. The existing `scripts/station/calibrate_camera.py` also supports file-based calibration.

**Belt scale:** Obtain at least three known pulse counts and independently measured travels with the actual DIP switches/load fixed. Record emitted pulses, not just duration or a speed setting. Enter samples as `[{"pulses": N1, "actual_mm": D1}, ...]`. Studio calculates total pulses / total measured millimetres. This form records measurements; it does not emit calibration pulses. If no valid belt scale exists yet, establish it with the lab's bounded pulse-test procedure before enabling Studio hardware movement. Do not mark an illustrative mapping as measured to bypass this requirement. A previous command such as `RUN 182` is a pulse rate, not automatically pulses/mm.

Validate the fitted scale on additional travels not used for fitting, at representative speeds/load. Compare commanded travel with a ruler/scale or independent fixture reading. Test the specimen, not only a mark on the belt, to reveal slip. Keep these fitting/check observations outside the final trial statistics.

**Stop line:** With measured camera and belt calibration loaded, hold a frame and pick two physical side marks spanning the belt. Set clearance/tolerance larger than the independently measured uncertainty and pulse resolution. The leading edge targets the line minus clearance. Verify laser run-in/clearance if a scan is planned. The existing firmware handshake and measured-calibration gates still apply. Arduino ACK/DONE confirms pulses, not actual millimetres. Direct live laser acquisition remains unavailable until its SDK adapter is validated.

## Proposed pilot (now 40 runs: see [station-calibration-procedure.md](station-calibration-procedure.md))

Use the ten original designs at three planned placements each (30 runs), then each of the two new textured specimens at those three placements (6 runs). Label each physical specimen and material; record which are repeated observations. This is 36 placements, not 36 independent physical specimens. If different materials/copies are the main comparison, rebalance the plan before collecting data. Use three placements covering the real working width/starting distances, include realistic rotations, and randomise the order. Add empty-belt/non-target trials separately if time permits.

Freeze camera, lighting, model weights, confidence, segmentation/anomaly thresholds, mapping, approach speed and stop tolerance for a session. Establish calibration and pilot settings first, then start a new evaluation session. Do not lower thresholds during a scored session to make misses disappear. Any tuned-on images become development data; collect a fresh test afterwards.

For each trial:

1. Place one known specimen, belt stopped. **Capture & hold**. In Trials, click **Start trial from held frame**. This saves initial detection evidence before a later successful positioning frame can replace it.
2. Review the saved baseline: actual pad count and correctly matched detections. Extra detections are false positives; missed objects are false negatives. Review the intended working-surface mask separately, excluding mounting flanges/holes.
3. For a positioning trial return to Control and click **Position at line**. Do not automate an unattended sequence of physical runs. Keep the stop accessible. Retain every stopped, missed or failed attempt.
4. Independently measure the final leading-edge error relative to the intended target (line minus clearance). Positive means beyond target, negative means short. Document instrument resolution/method. A residual from the same CV/homography used for control is internal feedback, not independent ground truth.
5. Return to Trials, enter specimen/session ID, baseline matched-object count, visual mask review, motion outcome, optional commanded/measured travel pair and independent stop error. Include failures, uncertainty and relevant observations in notes. **Record this trial** saves the final frame/run as well as the initial run reference. Capture a fresh placement for the next trial; duplicate held-frame records are rejected.
6. Export CSV. Source/overlay/inspection/configuration evidence remains in the saved runs referenced by each row; individual run ZIPs are available in Saved runs. Trials persist under `outputs/studio/trials/`, with any unfinished baseline in `trial-pending.json` after restart.

## Report the evidence

Report detection TP/FP/FN, precision and recall; visual mask-review counts; motion successes / attempts (including failures); independent travel/stop signed bias, MAE, RMSE, sample standard deviation and maximum absolute error, with measured sample counts. The dashboard separates model/configuration/session and simulation/hardware groups. Blank measurements remain missing, not zero. Changes during a trial are flagged in the CSV; do not mix those trials into a frozen-protocol result without explanation.

Contact/body IoU requires independently reviewed pixel masks, using the existing label editor/evaluation workflow. Visual mask judgement is not IoU. Ground-truth boxes and IoU matching are likewise required for a standard detector benchmark; the trial table is explicitly operator-matched counts. Include results by geometry/material and distinguish new-session known specimens from truly held-out specimens.

Record intact-pad PatchCore false alarms separately; keep damaged pads out of its normal memory bank. Neither anomaly scores nor preview scans establish damage severity or remaining grip strength. A 30–40-run pilot can establish feasibility and expose failures; report counts and uncertainty rather than claiming universal industrial accuracy.
