# Gripper Capture — Android data collection

Version 0.3.0 · 1 November 2026

Update 0.3.0 adds CAD-based arrangement guides for all 200 tasks, a portrait 3:4 live view, continuous-torch control in the native camera, recorded torch state and clearer zero-box diagnostics. The previous update 0.2.0 replaces the original video-frame capture with a native 12 MP still camera. Install over 0.1.0; the application ID and signing key are unchanged. Export existing data before updating as a backup.

A guided collection app for Komiljon’s gripper-pad detector. The Android phone owns the photos and collection record; the existing trained detector runs on the Mac over the same private Wi-Fi. This first version does **not** perform on-device ML or contact-surface segmentation. Its guide is a reproducible, coverage-aware task queue, not a learned optimisation system.

## Start with five trial captures

1. Update/download this repository. Keep your trained detector at `weights/detector.pt`. The reviewed-v2 model’s SHA-256 is `377059891dd72452c3629823c3633ce370b2906e93a99d4bdf3bf8695705d75d`; another one-class project detector can be selected explicitly.
2. On the Mac, open Terminal in the project and run:
   ```sh
   bash Start_capture_server.command
   ```
   Or select a checkpoint: `bash Start_capture_server.command --detector /absolute/path/to/best.pt`. Python 3.12 is recommended. First launch installs detector dependencies; it does not install the surface segmenter. Keep the terminal open. Allow incoming local connections if macOS asks.
3. Install the supplied debug APK on your Android phone. Allow installation for the browser/files app only if Android asks. Open **Gripper Capture**, allow camera permission, and tap **Open 12 MP camera**. The native rear-camera screen has a portrait 3:4 view and its own shutter. The APK is a development build, not a Play Store release.
4. Put phone and Mac on the same trusted Wi-Fi. In **Setup & pads**, enter the server URL and token printed by the Mac. Use the Mac’s Wi-Fi address, not `localhost`. Guest/university networks may isolate devices; use a private hotspot/network if necessary. The service uses a bearer token over local HTTP; do not expose its port to the internet.
5. Match P01–P10 thumbnails/names to your prints. Name B1–B4 after four actual backgrounds, e.g. light plain bench, dark matte sheet, textured wood, and a realistic patterned bench. Keep the physical backgrounds consistent. Set the actual lighting used.
6. Take five trial images: a grey pad, a PLA pad, a Flexible 50A pad, a pair, and a negative. Review the frozen frame, predictions and actual items. Export a ZIP and inspect it on the Mac **before** committing to all 200 shots.

If the server is unavailable, captures can still be saved as **Not evaluated**. It cannot honestly offer a success/miss assessment without a model result. The app stores photos privately on the phone until you export; export regularly and before uninstalling/clearing app data.

## The 200-photo guide

| Scene | Per background | Total |
|---|---:|---:|
| One pad: ten designs × three materials | 30 | 120 |
| Two pads: same and mixed materials | 9 | 36 |
| Three pads: one of each material | 3 | 12 |
| Negatives: two empty and three non-target hardware scenes | 5 | 20 |
| Realistic failure search: one per material | 3 | 12 |
| **Total** | **50** | **200** |

The queue groups work by background. Every single design/material appears once on each background. Pair/triple combinations, suggested yaw, view angles and lighting hints vary. Most views are near overhead (0–10° from the surface normal), with occasional mild oblique views (15–25°). Failure searches stay within realistic views up to about 30°. Contact faces remain upward for the planned laser-inspection use. These angles are suggestions; phone tilt is an approximate gravity measurement assuming a horizontal table, **not** measured camera-to-pad pose.

The plan assumes the same ten target designs in all three materials. Verify this against your actual inventory. Skip an unavailable task with a reason; it remains incomplete and can be reopened in Coverage. If you substitute an item, edit the **actual** design/material so the metadata stays truthful. Do not claim a balanced design/material dataset from task completion alone: check the actual-item counts after export.

Place the pad randomly within the view with margin around it. Rotate it in-plane. Use the suggested lighting only when practical, and record the lighting actually used. Aim for a sharp pad roughly 30–55% of frame width in single-pad shots. Keep multiple pads distinct. Avoid repeated almost-identical frames. Pairs/triples should include both easy and modestly cluttered arrangements; extras can cover realistic partial occlusion.

Include the cloudy/translucent Flexible 50A prints: they are part of the intended material range. Record their genuine difficult cases. Start with diffuse light and a contrasting matte background, then include ordinary inspection lighting across the other backgrounds. Do not judge quality from colour alone or remove failed translucent examples to improve a score. Ten new prints should have stable physical IDs; use A/B copy identifiers for multiple copies of one design, e.g. `FLEX-P01-A`.

## Visual guide for each task

Every task has a portrait reference illustration rendered from the supplied CAD models and the approved contact-face orientation. It suggests the actual task’s pad/material combination, in-plane rotations, positions, relative scale and a target camera tilt (usually 5° overhead or 20° for the mild oblique cases). Pair/triple layouts preserve relative CAD dimensions, use different arrangements, and keep the components inside the frame. Negative tasks show an empty scene or related non-target hardware.

Open **Suggested arrangement & view** to see the reference. **Show suggested positioning outlines** overlays approximate silhouettes on the live preview. The native 12 MP camera has its own **Position guide** switch and **Show example** button. Its caption shows the target tilt and approximate current gravity tilt. You move/tilt the phone and position the pads yourself: the app does not estimate object pose or require detection before taking a photo.

Match the general arrangement, with small natural differences. Colours are illustrative; this is not a photo-realistic appearance target or calibrated camera pose. If the hardware shown is unavailable, use a related non-target item and record it in notes, or skip. The optional overlays are views over the camera: they are not drawn into the original saved JPEG or sent to the detector. Guide geometry is never used as a ground-truth annotation.

Extra failure-search shots can depart from the reference to explore realistic views. Keep these distinct from the planned ordinary shots. Scene guide identifiers and the guide-manifest hash are saved with each capture; `scene_guides.json` is included in the ZIP so the intended scene can be reconstructed.

Rebuild the bundled guide illustrations (optional, original STL files required):
```sh
python -m pip install -r requirements-guides.txt
python scripts/build_scene_guides.py --models /path/to/STLs --contacts configs/confirmed_contact_faces.json
```

## Each capture

- Follow the suggested task, then tap **Open 12 MP camera**, frame the pads and press **Capture 12 MP**. It takes a native still and sends **that exact JPEG** for inference, even if live preview was already running.
- Choose Success, Missed pad(s), False positive(s), Both, Duplicate, Unsure, or Not evaluated. Low confidence is a separate checkbox. Success means all actual targets detected without extra detections at the recorded display threshold. For a negative, success means zero detections.
- Check the actual count, design, material and physical copy IDs. Confirm the actual-items checkbox. Add a short useful note for difficult cases. Save advances the plan; Retake discards the unsaved frame.
- Failure-search tasks do not require failure. Save success if no realistic failure is found. Use **extra example** for an additional failure or a normal successful comparison; extras do not advance the 200-task count.

Live feedback runs periodically through the Mac, not at guaranteed real-time frame rate. Its separate thumbnail is the last analysed frame; live boxes are deliberately not overlaid on a newer moving view. Frozen capture boxes align to the saved frame. The display threshold defaults to 0.25; candidates down to the server minimum (normally 0.05) are retained in JSON. If the server returns zero candidates, lowering the display slider cannot recover boxes discarded upstream. The review screen now shows this distinction, the model name/hash and actual photo dimensions. A connection error is displayed as unavailable, not as zero detections.

Both live view and review use a **width 3 : height 4** portrait frame. If the browser stream is another ratio, live view uses a centred crop and sends the identical crop for its preview prediction. This does not crop or shrink the saved native still. Browser preview and the native camera can still differ in field of view and exposure; judge a saved photo using its own predictions.

The native camera has a **Torch** checkbox (where available). It applies continuous light to both native preview and the still exposure, remembers the choice, and records the selected camera torch setting in `camera_settings.torch_enabled` and the top-level capture metadata. Earlier builds forced the torch off; the phone’s quick-settings flashlight state was not a guarantee of the native exposure lighting. Check this control before a with/without-light comparison. The optional browser preview does not set or promise the native torch state.

For detection, start with fixed, diffuse illumination and a contrasting matte background. Avoid clipped bright patches on white resin and glare on cloudy Flexible 50A. Save representative failure scenes as well as successful examples. A useful pilot is the same ten pad setups with ordinary lab lighting and then added light, keeping distance, pose, background, checkpoint and threshold fixed. Keep paired images in the same data split. Later scratch/crack inspection may need a different illumination geometry. A score is not a calibrated probability of correctness.

## Export and labelling later

Export ZIP uses Android’s file picker: save to Downloads, Drive or another provider you choose. The app itself does not automatically upload to a cloud service.

- `images/<capture_id>.jpg`: unannotated original captured JPEG photo, without burned-in boxes.
- `metadata/<capture_id>.json`: planned/actual items, session/sequence, UTC date, background, actual lighting, approximate tilt, stream/capture dimensions, camera settings, model identity/SHA/settings, raw predictions, display threshold, your tag and notes.
- `manifest.csv`: one row per photo with paths and IDs.
- `capture_plan.json`, `collection_state.json`: reproducible plan and saved progress/skips. Pairing token is excluded.

Saved photos are **3000 × 4000 pixels: 12 MP, portrait 3:4**, from Camera2 still capture, independent of the optional lower-resolution live preview. The app selects a rear-camera 4:3 JPEG mode between 12 and 13.5 MP, corrects orientation, and only downsamples if the native mode is slightly larger than exactly 12 MP (e.g. 4080×3060). It never enlarges a lower-resolution frame or crops a different aspect ratio. If no compatible mode is exposed, capture fails with an explanation. Metadata records native/output dimensions and any rotation, downsampling or JPEG re-encoding. Existing upright 3000×4000 camera JPEG bytes are preserved. These are processed JPEG photos, not RAW; Camera2 processing can differ from the Samsung stock camera app. Inspect sharpness/framing in trial captures. There are no ground-truth boxes/masks yet. Human outcome tags and model predictions are **not** detection labels. Review and annotate all target instances later, including negative frames, using the project editor. Keep original exports unchanged.

Check an export with:
```sh
.venv/bin/python scripts/verify_capture_export.py /path/to/Gripper_capture.zip
```

Keep scenes from the same capture sequence together when splitting data. All failure-guided images are development data. Reserve a later ordinary capture session for independent testing; do not tune thresholds on it. Compare old/new detectors on the same untouched real test set, reporting misses and false positives by material/background as well as aggregate precision/recall.

## Build from source

Open `android/` in Android Studio with JDK 17 and Android SDK 35, or:
```sh
cd android
./gradlew assembleDebug
```
Gradle 8.9 / Android plugin 8.7.3. Output: `app/build/outputs/apk/debug/app-debug.apk`. Native Android API 26+; Samsung A55 is the intended first device. Requires a current Android System WebView with camera support. The wrapper downloads Gradle and SDK dependencies on first use. `local.properties`, SDKs, builds, token files and capture data do not belong in Git.

An SDK-only alternative is available for the dependency-free shell:
```sh
ANDROID_HOME=/path/to/android-sdk bash scripts/build_android_sdk.sh
```
It requires JDK 17 tools on PATH, Python 3 and Android build-tools 35.0.0. Use the same development signing keystore for updates (`GRIPPER_DEBUG_KEYSTORE` can select it); otherwise Android requires reinstalling. Export your captures before any uninstall.

## Validation status

Automated checks cover plan balance/progression, authenticated prediction requests including a full 3000×4000 image, exact-frame hashes and prediction provenance, export validation, the native size policy, and the 12 MP still-to-review UI bridge using a fixture. Both the APK and camera classes compile. Native Camera2 operation remains untested on the A55. A successful APK build does not establish phone-camera quality, Wi-Fi connectivity, detector accuracy, or Android file-picker behaviour. Test those with the five trial captures above on the actual phone before collecting the full dataset. This app changes acquisition, not the detector weights; improvements depend on subsequent human annotation and retraining.
