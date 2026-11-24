# Gripper Capture — Android data collection

Released installer: 0.4.2 · 24 November 2026

## 0.4.2 — easier pairing and specimen entry

Built and signed **Gripper_Field_Test_0.4.2.apk**. Its application ID (`uk.ac.bham.grippercapture.fieldtest`) and signing certificate match the delivered 0.4.1 standalone APK; the version code increases from 5 to 6. Install it over **Gripper Field Test** without uninstalling or clearing its data. The original Gripper Capture app remains separate. Android compilation, Java address tests, both Node UI workflow fixtures and seven API/export tests pass. APK signature, alignment, ZIP integrity, launcher/activity classes and embedded assets were checked. Installation, networking, Camera2 and export on the actual phone remain to be checked.

- The Mac launcher serves plain HTTP. A TLS packet-header error can indicate that `https://` was used against it. In the existing app enter `http://<Mac-IP>:8766` and the same token. The exact phone configuration has not been inspected, so this remains a likely diagnosis.
- **Save & test connection** checks the authenticated `/health` response before replacing the saved connection. It distinguishes detector-only operation from all-three-stage readiness. Redirects are not followed. Bare local IPv4 addresses and `.local` names expand to HTTP on port 8766. Explicit HTTPS remains HTTPS: a separate user-clicked correction is offered only for local addresses on port 8766; certificate verification is never bypassed.
- Field test opens first. A dated test name is filled automatically, 50 remains the default target, and extra setup details are optional. Fixed-mount confirmation remains required; lighting is recorded separately.
- P01–P10 keep their existing geometry IDs and reference pictures. Select a material and physical copy letter once; IDs follow the existing `PLA/RESIN/FLEX-Pxx-A` convention (`FLEX80` for Flexible 80A v2). New specimen conditions default to **unknown**. Saved specimens and the last scene persist for reuse in any order. Other design names remain possible.
- **Next trial · keep these pads** clears scene notes, keeps the selected specimens and requires another pre-analysis confirmation. It leaves stage reviews pending; it never fills in success ratings. Original-save-before-inference and failed/excluded trial retention are unchanged.
- The owner's 24 November inventory photograph is not a catalog ordering or a material/condition label. Several pieces show their mounting sides; no per-object P01–P10 or resin-grade mapping has been inferred from it. Match pictures and confirm actual material once, and keep physical A/B identifiers attached to the same objects. A count of 50 still means photo trials, not an asserted 50 distinct specimens.

Reproduce the build checks:

```sh
node tests/test_field_ui.cjs
node tests/test_connection_ui.cjs
mkdir -p /tmp/gripper-server-address-test
javac -d /tmp/gripper-server-address-test android/app/src/main/java/uk/ac/bham/grippercapture/ServerAddress.java tests/ServerAddressTest.java
java -cp /tmp/gripper-server-address-test ServerAddressTest
ANDROID_HOME=/path/to/android-sdk bash scripts/build_android_sdk.sh --standalone-field-test
```

Build 0.4.2 with the **same signing keystore used for the 0.4.1 standalone APK**, retaining `uk.ac.bham.grippercapture.fieldtest`, to update that app with its captures intact. Do not replace the keystore or ask the owner to uninstall to resolve an update failure. APK signature/version/assets checks passed. Remaining A55 checks: HTTP pairing, wrong-token handling, all-stage readiness, remembered IDs, Camera2 capture and export. No physical trials or accuracy measurements are implied by these software checks.

## If Android says “App not installed”

Use **Gripper_Field_Test_0.4.2.apk**. It installs as **Gripper Field Test** (`uk.ac.bham.grippercapture.fieldtest`) alongside the original Gripper Capture app. If 0.4.1 Field Test is already installed, this is a same-package, same-certificate update and uses its existing storage. A first Field Test installation starts empty: photos in the original Gripper Capture app stay there and are not transferred automatically. Keep both apps and their data intact.

The reported 0.4.0 installation failure has not been diagnosed from an Android package-manager error. Its APK signature, ZIP integrity and alignment pass local verification. The standalone package is a workaround for potential update conflicts, not a confirmed diagnosis of that failure. Installation and camera operation still require a check on the phone. If this separate installer also fails, retain the full Android error for diagnosis rather than uninstalling the original app.

## Fixed-mount field testing — new in 0.4.0

The **Field test** tab collects a prospective station-photo test separately from the original 200-task development queue. Put the phone at the planned camera position on the top mount. The default target is 50 photos, adjustable before starting a session. The app preserves every saved attempt, including offline, missed and excluded trials, and records physical specimen IDs and known conditions before inference.

1. Export existing phone captures as a backup. Install the standalone APK above to keep the original app separate. A regular `debug` APK retains the original application ID and can update it only when its signing certificate matches and its version code is at least the installed version. Matching the currently installed certificate has not been verified. Do not uninstall or clear app data to update.
2. On the Mac, run `bash Start_field_test_server.command`. This enables the existing detector, U-Net and PatchCore pipeline using `weights/active.json` (currently v3). The launcher installs the full inference dependencies if needed. A stage-3 damage checkpoint is required. Stop the old capture server first if port 8766 is occupied. The terminal prints the server URL and pairing token.
3. Connect phone and Mac to the same trusted private network, then save that URL/token in **Setup & pads**. Phone-side inference is not included in the APK.
4. Open **Field test**, confirm the fixed phone position and start. The test name is automatic and the default is 50 photos; use the optional setup section to change either or add notes. Confirm the actual lighting before capturing. Previous collection photos in the original app remain there.
5. Choose 0–3 actual pads. On first use, match each design picture, select its actual material and keep a copy letter (A, B…) tied to that physical object. The specimen ID fills automatically and is remembered for later selection; custom/new design names are allowed. Select the condition (`intact`, `damaged` or the default `unknown`), check position/lighting and confirm before taking each photo. Empty-belt and non-target clutter scenes can use zero target pads.
6. Tap **Capture trial · 12 MP** and use the native camera shutter. The original JPEG is committed to phone storage **before** analysis. The exact stored bytes are sent to the Mac. There is no post-result discard/retake button for a saved field trial. If the network or model fails, the trial remains visible as unscored; retry analysis of that same saved photo later.
7. Toggle original/model overlay and visually review detection, body/contact masks, and the surface score. Good/bad manual ratings are never filled in automatically. Excluding a blurred frame requires a reason and preserves it in the export. An unknown condition cannot establish stage-3 correctness. These are human visual checks, not numerical precision/recall or mask IoU.
8. Export **this test ZIP** from the Field test tab. This exports the selected session, including every attempt, rather than mixing in the training collection. Send the ZIP with the original photos and outputs for later review/annotation.

The first successful inspection locks hashes of all three models, detector/mask/damage thresholds, runtime versions and inference source code for the session. Subsequent requests carrying a different server profile are rejected and remain unscored; start a new session after intentionally changing models or thresholds. A saved successful result is reopened without rerunning the model. Session definitions and original specimen records cannot be edited through the review controls.

Use ordinary planned scenes rather than searching selectively for good outcomes. Keep the mount, camera/lighting and settings consistent, record genuine failures, and vary pad position/rotation in the real belt view. Fifty photos of ten pads are **50 image trials and ten physical specimens**; repeated views are correlated. New fixed-mount photos of previously trained-on pad designs/specimens test the acquisition conditions, not unseen-design/specimen generalisation. If these photos are later used for training or threshold tuning, collect a fresh test for the updated model. The app cannot establish prior specimen independence automatically.

### Field-test export

- `images/`: original 3000 × 4000 JPEGs, including unscored/excluded captures.
- `metadata/`: specimen IDs and pre-analysis conditions, trial IDs/order, camera/lighting data, inspection status, inclusion/exclusion reasons and separate manual stage reviews.
- `inspections/`: successful three-stage JSON with detection boxes, exact body/contact RLE masks and contours, PatchCore scores/status/thresholds, inference duration, original-image SHA-256, model hashes and locked inspection profile.
- `overlays/`: review JPEGs showing boxes, masks and surface heat. These are downscaled previews; coordinates and masks still refer to the full original photo.
- `evaluation_sessions.json`: target, setup and frozen model/settings definitions.
- `evaluation_manifest.csv`: one row per saved field trial, including unscored and excluded attempts.
- `evaluation_summary.json`: attempted/analysed/excluded/reviewed counts. Quantitative accuracy remains empty until independently annotated and scored.
- The common `manifest.csv` includes `collection_role`, session and trial identifiers. No pairing token is exported.

Check an export and produce a descriptive summary:

```sh
.venv/bin/python scripts/verify_capture_export.py /path/to/Gripper_field_test.zip
.venv/bin/python scripts/summarize_field_evaluation.py /path/to/Gripper_field_test.zip \
  --output outputs/field_test/summary.json
```

The summary reports actual image/specimen counts and human visual ratings, with unavailable results kept distinct from zero detections. It does not manufacture detection accuracy, segmentation IoU, or damage performance from predictions alone. Detection precision/recall needs reference boxes and a matching rule; mask IoU needs independent masks; quantitative damage classification needs known conditions and an explicit prediction-to-specimen association. PatchCore remains appearance anomaly scoring, not crack-size, damage-severity or remaining-strength estimation. This is a three-stage **photo** test, not a laser/conveyor-motion validation or a guarantee of fixed-camera calibration.

Validation: SDK compilation/signing, socket-free API/provenance/ZIP tests and a native-bridge UI workflow fixture cover successful and offline trials, model-profile rejection, manual reviews, exclusions and export. The real active v3 pipeline was also run locally on an existing photograph and produced a detection, body/contact masks, PatchCore result and overlay. Device installation, Camera2 operation and Android file-picker export remain to be checked on the Samsung A55; no new physical test photos or performance results were collected by this update.

## Original guided collection

Update 0.3.0 adds CAD-based arrangement guides for all 200 tasks, a portrait 3:4 live view, continuous-torch control in the native camera, recorded torch state and clearer zero-box diagnostics. The previous update 0.2.0 replaces the original video-frame capture with a native 12 MP still camera. Install over 0.1.0; the application ID and signing key are unchanged. Export existing data before updating as a backup.

A guided collection app for Komiljon’s gripper-pad detector. In **Collect**, the Android phone owns the photos and collection record; detector feedback runs on the Mac over the same private Wi-Fi. **Field test** adds full three-stage inspection on the Mac. The app does not run on-device ML. The collection guide is a reproducible, coverage-aware task queue, not a learned optimisation system.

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
# Separate app for phones that reject an update to the original app:
./gradlew assembleFieldTest
```
Gradle 8.9 / Android plugin 8.7.3. Output: `app/build/outputs/apk/debug/app-debug.apk`. Native Android API 26+; Samsung A55 is the intended first device. Requires a current Android System WebView with camera support. The wrapper downloads Gradle and SDK dependencies on first use. `local.properties`, SDKs, builds, token files and capture data do not belong in Git.

An SDK-only alternative is available for the dependency-free shell:
```sh
ANDROID_HOME=/path/to/android-sdk bash scripts/build_android_sdk.sh
# Separate app, output android/app/build/outputs/apk/fieldTest/app-fieldTest.apk:
ANDROID_HOME=/path/to/android-sdk bash scripts/build_android_sdk.sh --standalone-field-test
```
It requires JDK 17 tools on PATH, Python 3 and Android build-tools 35.0.0. Use the same development signing keystore for in-place updates (`GRIPPER_DEBUG_KEYSTORE` can select it). When the original key is unavailable, use the standalone build to preserve the original app and its private captures.

## Validation status

Automated checks cover plan balance/progression, authenticated prediction requests including a full 3000×4000 image, exact-frame hashes and prediction provenance, export validation, the native size policy, and the 12 MP still-to-review UI bridge using a fixture. Both the APK and camera classes compile. Native Camera2 operation remains untested on the A55. A successful APK build does not establish phone-camera quality, Wi-Fi connectivity, detector accuracy, or Android file-picker behaviour. Test those with the five trial captures above on the actual phone before collecting the full dataset. This app changes acquisition, not the detector weights; improvements depend on subsequent human annotation and retraining.
