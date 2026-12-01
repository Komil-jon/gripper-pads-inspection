# FYP logbook
Komiljon Kosimov | Supervisor: Prof Edward Stewart

Dates follow the saved notes; exact work times were not recorded. Earlier meeting dates still need confirmation.

This is the single combined logbook. It merges the repository logbook with the copy kept on Eternal (which alone held the 9, 12 and 13 November entries) and fills 14–24 November from the dated notes and commit history.

## Earlier supervisor discussion (date unconfirmed)
- Compared two ideas: robot slip/grip adjustment, and condition assessment using a camera plus another sensor.
- Edd preferred condition assessment as the more feasible FYP; robotic handling could follow once inspection works.
- Edd suggested a rotating base with laser scanning, or a positioning machine to build a 3D point cloud.
- I proposed using the camera to locate possible scratches/cracks, then scanning those areas instead of the whole object.
- Edd advised documenting work between meetings, including failed attempts. Applying engineering principles matters more than downloading a working demo.
- [Initial discussion slides](https://plans.eternal.uz/#library&file=file_52a931817f0d03ec99bafd589994225e)

## 13 October 2026
- Broadened the application from 3D-printed inserts to clamping/gripper components, including silicone contact pads.
- Proposed classifying components as usable, needing review or needing replacement by comparing damage measurements with a physical test.
- Need to establish whether visible damage actually reduces grip/holding performance before setting severity thresholds.
- Prepared an email draft asking Edd when I could see the scanner and learn its setup.
- Still need its model and measurement specifications; the reported accuracy/unit is unconfirmed.
- Concern: printed layer lines could be mistaken for damage. Material and specimen type remain undecided.

## 15 October 2026
- Prepared risk-assessment and ethics drafts using the supplied templates; asked for the original fonts/layout to be preserved.
- Started the logbook and gathered the course logbook guidance.
- Forms still need review; project plan remains to be completed.
- Need equipment access/training details and the final test procedure to finish the paperwork.

## 16 October 2026
- Prepared a three-slide update covering the inspection idea, draft paperwork and questions for Edd.
- Uploaded both presentations and the Markdown logbook to the FYP project in Eternal.
- No experimental results yet: camera-to-scanner mapping, surface scans and functional testing are still to be done.
- Next: see the scanner, choose one component/material, and check whether camera-visible defects can be measured by it.
- Need to agree a repeatable functional test and how its results will define the three condition categories.
- [Progress slides](https://plans.eternal.uz/#library&file=file_0cf9137ac49d84cb7cc5dd055a22427b)

## 20 October 2026
- Planned initial silicone/resin blocks with different surface textures; PLA is another option. Material and final component are still undecided.
- Considered flat, grooved/textured and V-shaped contact surfaces; start with a few specimens before printing batches.
- Discussed scratches, sliding wear and repeated loading to create damage. UV ageing of PLA is exploratory; visible cracks are not guaranteed.
- Proposed CV stages: locate the specimen, isolate its surface, then identify suspected scratches/cracks for laser inspection. Customise and evaluate the method on my specimens.
- Need to separate damage from layer lines and intended texture, and compare measurements with a physical performance test.
- Printing and damage tests are planned; no new experimental results recorded.

### Next steps
- Confirm printer/material options and the scanner's resolution and surface compatibility.
- Choose one geometry/material; make a small pilot with intact controls and record the damage conditions.
- Capture before/after images and scans; check defect visibility before expanding the dataset or training the model.

## 21 October 2026
- Revised the Gantt chart towards the supplied weekly-grid example, keeping Poppins and the purple/sage palette; added milestone and deliverable columns.
- Prepared a seven-word title and 95-word summary for the Week 4 pack.
- Kept the supplied risk and ethics form layouts. Edd still needs to confirm the final ethics question and review/sign the risk assessment.
- Next: review the pack with Edd on 22 October; confirm the Canvas submission cutoff and scanner access.

## 23 October 2026
- Edd suggested a short management reflection comparing the original plan with what changed, why, and what I learned from mistakes. Keep a record as the project develops.
- Edd usually skims appendices; refer to important supporting material from the main report.
- Discussed load testing with a screw clamp. A spring clamp or actuated robotic gripper could be alternatives; need a way to apply and measure force repeatably. No fixture chosen yet.
- Edd advised against giving pretrained vision a third of the project coverage. Explain my own contribution, modifications, experiments and analysis.
- I am leaning towards replaceable pads on automated robotic grippers: inspection could be useful where operators are not continuously present. This is a preferred direction, not a final application decision.
- Next: look at common pad shapes and textures before designing a small printed pilot. Choose the mounting and load-measurement method before scaling up.

## 28 October 2026
- Have 100 initial phone scenes. Plan another 50–100 after the Flexible 50A prints, with mixed components and backgrounds.
- Started with fingertip detection and visible contact-surface localisation; damage detection comes later.
- Supplied ten target STL designs and five related hardware designs. Confirmed the proposed contact faces on all ten targets.
- Reviewed a 12-scene synthetic pilot and approved expansion. Asked for less ideal materials/backgrounds and variable part counts and poses.
- Used AI-assisted rendering scripts to produce 600 labelled scenes at 1024 × 768: 910 target instances, 91 per design, and 90 negative scenes.
- Kept whole-component and contact masks separate and linked by instance ID. Checked all image/mask files and the COCO annotation round trip.
- The first render pass had an incorrect dark background material; corrected it before export. Added roughness, print-like texture, exposure and background variation.
- The mask PNGs look black because instance IDs are small values, not display colours. Keep these originals for training; added separate colour previews.
- Blender is installed on my Mac. The delivered images were rendered with Pyrender/EGL; the optional Blender scripts have not been run on my Mac.
- Created the gripper-pads-inspection GitHub repository. Upload is currently blocked because the connected account cannot access it.
- No model trained yet. Reviewed training options; a small detector plus crop-based U-Net is the proposed route, pending my model choice.
- [Evidence: dataset validation](dataset_validation_v1.json), [mask format](mask-format.md), [training options](training-options.md).
- Next: label a real-image subset, reserve independent test captures, and verify one physical CAD dimension before camera-to-laser calibration.

### CV implementation — later on 28 October
- Approved the detector-plus-U-Net route. GitHub access now works; uploaded the prepared source, examples and logbook while preserving the initial repository commit.
- Added YOLO11n training and a U-Net with an ImageNet-pretrained ResNet-18 encoder. Kept component/contact outputs independent so their masks can overlap.
- Added crop/padding logic, bitmap masks, checkpoint saving/resumption, prediction overlays and full-image evaluation using detected or ground-truth boxes.
- Nine data/loss tests passed. Tiny CPU runs completed for both models; checked U-Net resumption and checkpoint backups. These ran in the hosted environment, not on my Mac or Colab.
- The first encoder-weight download failed in the hosted proxy setup. Switched to the official Torchvision ImageNet checkpoint and verified loading/training.
- Smoke predictions are not yet useful performance results. Full training and evaluation on independent real images remain to be done.
- Prepared a Colab notebook with three-epoch timing benchmarks, optional Drive backups and full-run cells. Notebook syntax checked; no Colab session run yet.
- Training-time ranges for my M4 and Colab are estimates. Next: run the benchmark on the actual hardware, then train and inspect real-image failures.

### Colab baseline and real photos — 28–29 October 2026
- Ran the synthetic-only training in Colab. Saved run: 20261028_184429_507931; checkpoints and evaluation files are in Drive.
- Synthetic diagnostic test (60 images): detector precision 91.0%, recall 97.8%; end-to-end body IoU 81.2%, contact IoU 69.8%. These are not real-photo accuracy or mAP.
- Uploaded the full 100-photo ZIP from my Mac. Eternal initially exposed only 58 cloud copies; used Drive to access the complete set.
- The original ZIP exceeded the download tool's 256 MiB limit. Ran a CPU preparation notebook: 100 upright images, 1536 × 2048, with mappings to untouched originals.
- Created AI-assisted draft labels for 273 components: 232 target fingertips and 41 related hardware parts. Reviewed source/overlay views; corrected frame-shaped hardware and back-facing contact labels. These labels still need an independent human check.
- Kept 13 difficult images for correction rather than training/scoring them. Froze 56 real train, 14 validation and 17 test images by conservative layout families. Same session/backgrounds and physical specimens still recur.
- Tested the synthetic model on the 17 real test photos: 40 correct detections, 15 false detections, 10 misses; precision 72.7%, recall 80.0%, body IoU 48.4%, contact IoU 30.5%. Provisional agreement with draft masks.
- With correct boxes supplied, real body/contact IoU became 94.3%/74.9%. Object localisation is a major source of the end-to-end errors.
- Prepared the combined archive: 600 synthetic + 100 real photos, but only 480 synthetic + 56 real enter training. Added a 30-epoch adaptation/comparison notebook; full adaptation has not run.
- Added a local camera demo and tested three saved-video frames on CPU. Mac camera operation and M4 speed remain untested. Fixed a Python-version-specific path object in the saved U-Net checkpoint and supplied portable demo weights.
- Eleven tests passed. A tiny one-epoch mixed-data check verified initial-checkpoint loading, the real validation split and backups; its scores are not project results.
- Next: review/correct the real masks, run mixed adaptation, compare the frozen real test scores, and try the local camera demo. Damage detection, laser calibration and functional grip tests are still pending.

### Camera demo and stationary inspection — 29 October 2026

- I see many false positives in pad detection. Contact-surface prediction looks reasonable when the correct pad is detected; improving detection is the priority.
- I am running the new mixed-data Colab comparison. Results are still pending.
- Keep camera/video and still-image inspection in one GitHub project, using the same installed detector/U-Net pair.
- Added triggered camera capture or photo input exporting pad/contact boxes, outlines, centroids and exact masks as JSON, tied to the saved upright image and checkpoint hashes.
- JSON uses image pixels. Camera-to-scanner calibration is still needed before locating a physical scan region; no machine commands are generated.
- Try a more selective confidence for the demo, then choose it on validation data. Collect actual camera false positives/empty scenes as hard negatives and review the drafted real labels.
- Development verification: 13 unit tests passed; saved-photo inference and JSON/preview readback checked. Mac camera capture and scanner mapping remain untested.

### Real-label review interface — 29 October 2026

- Finished the second Colab run. Mixed-data model: 41 correct detections, 5 false positives, 9 misses on the same 17 test photos; precision 89.1%, recall 82.0%, contact IoU 48.4% at confidence 0.25. Scores still use draft labels.
- On inspecting the annotations, most object/body labels look fine but many contact-surface labels need correction. This is separate from the earlier observation about model predictions.
- I want to tick correct labels and edit the wrong surfaces myself, without asking for each change.
- Added a local editor in the same GitHub project: per-object/image approval, closed polygons with movable points, add/subtract regions, brush/eraser, zoom/pan and undo.
- Edits autosave separately from the original dataset; export rebuilds ID masks and COCO annotations. The 56/14/17/13 split stays unchanged.
- Four backend tests passed. Checked a full 100-photo export: all 355 COCO masks round-trip exactly. Browser interaction checked through a preview fixture; actual Mac launcher remains to be tried.
- Next: review the contact faces, export the corrected version, then compare both models again against the same corrected labels.

### Corrected dataset and next training run — 29 October 2026

- Finished manually reviewing/correcting all 100 real photos and exported Gripper_real_v1_reviewed.zip. All images and objects are marked approved.
- Corrected contact masks in 77 photos and target-body masks in 34. Export now contains 237 target fingertips, 41 hardware instances and 137 visible contact surfaces.
- Validated original image hashes, exact COCO/PNG agreement, areas, boxes, mask nesting and the frozen 56/14/17/13 split. The corrected test has 53 target instances; old draft-label scores cannot be reused.
- Prepared a fresh Colab run from the synthetic-only checkpoints, with real training photos repeated four times, up to 50 epochs and validation-based early stopping. Repetition gives 704 training exposures from 536 unique images; it adds no new photographs.
- Select U-Net checkpoints by contact Dice; select detector confidence on validation images before evaluating the held-out test. Re-evaluate the synthetic baseline, old mixed model and new candidate against the same corrected labels.
- Dataset building and detection export checked locally; three new preparation/threshold-counting tests passed. Full GPU training is not running in the assistant environment; the new Colab notebook is prepared for execution.
- Next: run the reviewed-label notebook, inspect the three-model comparison and then test the chosen checkpoint pair with the laptop camera.

### Training results and demo setup — 29 October 2026

- Finished the reviewed-label Colab run and compared all three models on the same 17 corrected real test photos.
- Latest model: 44 correct detections, 4 false detections and 9 misses; precision 91.7%, recall 83.0%, contact IoU 60.1% at confidence 0.25.
- Contact IoU reached 90.9% with correct object boxes. Detection and box placement remain the main limitation.
- Confidence 0.75 reduced false detections but missed 20 of 53 fingertips. A higher threshold is not automatically better.
- Webcam startup first failed because of Python 3.9, then missing model files. Launcher fixes, the reviewed-v2 weights and model-folder selection are available; successful live operation is still unconfirmed.
- Keep the test-set limitations clear: small, same-session data; several training settings changed together.

## 30 October 2026

- Started printing flexible-resin specimens and checked washing, drying, support-removal and curing requirements. Finished specimens and their performance still need checking.

## 1 November 2026

- Prepared the Supervisor Meeting 2 progress response and logbook evidence. Keep completed work separate from ongoing tests.
- Next: test the camera demo, capture flexible specimens and difficult non-target scenes, and investigate remaining false detections.
- Next: agree a repeatable damage/load test and try camera/laser inspection on a small damaged-specimen pilot. Calibration and condition-severity thresholds are still pending.

### Guided Android collection — 1 November 2026

- Have ten new Flexible 50A prints, alongside PLA and grey-resin specimens. Flexible prints look cloudy/translucent; include them and record difficult cases.
- Planned 200 new photos across four backgrounds, mainly contact-face-up: 120 single-pad scenes, 36 pairs, 12 triples, 20 negatives and 12 realistic failure searches. Extra failure/success examples can be saved separately.
- Prepared an AI-assisted Android capture app and Mac detector service. The app suggests designs/materials/views and exports original JPEGs, exact-frame predictions, my outcome tags and metadata for later manual labelling.
- Six Python tests, task-progression tests and a browser/fake-camera flow passed. Android APK built and signature/assets checked; actual A55 camera, Wi-Fi pairing and phone export remain untested.
- Next: check five trial captures and their exported files, then collect/label the new development photos. Keep a separate ordinary capture session for final testing; do not require every failure-search shot to fail.

### App trials and visual capture guides — 1 November 2026

- Tried the Android app: a photo returned zero detections across the available thresholds. Detection improved greatly with added flashlight illumination; the particular missed image still needs examining.
- Clarified portrait framing: width three, height four. Native captures are 3000 × 4000; changed the live preview and its inference crop to the same ratio.
- Found the native camera forced the light off. Added a continuous-torch switch for native preview/stills, recorded the setting, and clarified server filtering versus the display threshold. Default display threshold remains 0.25.
- Requested a visual reference for each of the 200 tasks. Prepared CAD-based layout/view illustrations and optional positioning outlines; I will position the pads and tilt the camera myself. These guides are not measured poses or annotations.
- Eight Python tests, preview/diagnostic tests and the browser capture flow passed; APK builds and update signature verified. Native guide/torch operation on the A55 still needs checking.
- Next: try the updated app, compare the same placements with/without added light, then collect the planned photos plus useful failures. Send the originals for initial pad/contact-surface labels and review them manually before training.

### Surface damage stage — 1 November 2026

- I want scratch/crack detection on the contact surfaces as a pipeline stage after pad detection and contact segmentation, tried on my webcam. I will scratch a few spare prints for it.
- Chose PatchCore anomaly detection over pretrained crack detectors. Those are trained on concrete, roads or steel and would confuse print layer lines with damage. Supervised scratch detection would need labelled damaged photos I don't have yet.
- PatchCore learns only from undamaged contact surfaces, stored at four rotations. It scores only patches inside the eroded contact mask, so background and hardware are ignored. Stages 1–2 are unchanged.
- Added a build script (reviewed-dataset masks and/or undamaged webcam frames), a good-versus-damaged evaluation with threshold selection, webcam red heat with OK/CHECK labels, and `surface_damage` in the inspection JSON.
- Development checks used a randomly initialised backbone on synthetic textures; they cover code paths, not accuracy. Real performance is unmeasured.
- Next: build `weights/damage.pt` from the reviewed photos and webcam frames of good pads. Then photograph scratched/cracked prints (one per photo, all materials), set the threshold and confirm on a separate session.

### Second real batch drafted — 3 November 2026

- Collected 98 guided Android photos (native 12 MP, B1 brownish towel and B2 blue towel, natural light). T017 and T026 were skipped because those pads are not printed yet.
- My own tags on the app's live detections: 33 success, 39 missed pad, 13 false positive, 10 both, 3 uncertain. The reviewed-v2 model performs much worse on the new scenes than its 17-image test suggested, especially on translucent Flexible 50A.
- The assistant drafted labels for all 98 photos: a box drawn for every object by visual inspection (each photo's pad count matches my capture tags: 118 pads plus 6 non-target parts in negative scenes), MobileSAM body masks, and contact faces from the reviewed-v2 U-Net. Where the U-Net failed (78 of 118 pads), the contact face is approximated by shrinking the body mask. Those photos are flagged in the editor.
- Images are resized from 3000 × 4000 to 1536 × 2048, as in real_v1. Split: 77 train / 21 held out as test_real_v2 (stratified by material). Single session, so test_real_v2 is a development check, not a final test.
- Labels are AI drafts and need my review in the label editor before training. Dataset: data/real_v2 (not in Git).
- Next: review in the editor (`bash Start_label_editor.command --dataset data/real_v2`), export Gripper_real_v2_reviewed.zip, run notebooks/train_v3_colab.ipynb and compare against reviewed-v2 on test_real and test_real_v2.

### v3 training on both real batches — 3 November 2026

- Reviewed and approved all 98 real_v2 photos in the label editor and exported Gripper_real_v2_reviewed.zip.
- The first Colab attempt stopped at the self-test step: the code ZIP was missing the capture-plan files that two tests need. Rebuilt the ZIP from the full repository; all 33 tests passed; reran.
- Run v3_20261103_215402_853144: synthetic + 56 real_v1 + 77 real_v2 training photos (real repeated 4×). Validation selected confidence 0.75.
- test_real_v2 (21 photos, 24 pads): v3 recall 1.00, precision 0.92, contact IoU 0.90. Reviewed-v2: recall 0.38, contact IoU 0.33, and none of the 12 Flexible 50A pads found. At 0.75, v3 had 24/24 pads with no false detections.
- test_real (17 photos): v3 recall 0.81 vs 0.83 and contact IoU 0.53 vs 0.60, i.e. no improvement on the original scenes.
- Limit: test_real_v2 shares a session and specimens with training. The final inspection background is untested.
- Next: install v3 as weights/v3 alongside reviewed-v2, try the webcam demo, choose a matte, high-contrast uniform inspection background and capture a fresh session for an independent test.

### Stage 3 surface damage brought onto main — 4 November 2026

- The PatchCore damage stage from 1 November was on a separate branch with no common history with main. Ported it onto main; all tests pass with stages 1–2 unchanged.
- Fixed the model build: it only accepted one dataset, and its default split names did not match the real exports (train_real/val_real), so it would have found no surfaces. It now takes real_v1 and real_v2 together.
- Added `scripts/score_good_surfaces.py`, a false-alarm check on held-out undamaged pads that works before any damaged photos exist, and `notebooks/build_damage_colab.ipynb` to build the Wide-ResNet-50 model on a GPU.
- The pretrained backbone cannot be downloaded in the assistant environment, so only code paths were checked there (random backbone). Real scores come from the Colab run.
- Next: run the notebook. Then scratch/crack spare prints of each material, photograph them with matching undamaged pads, set the threshold with `evaluate_damage.py`, and confirm on a separate session.

### First PatchCore damage model — 4 November 2026

- Run damage_20261104_005919 (Colab T4): Wide-ResNet-50 memory bank from 129 undamaged contact surfaces in 82 real_v1 + real_v2 train/val photos, at four rotations (9,740 patches after a 10% coreset). The provisional threshold of 2.87 is the highest score among 34 held-out undamaged surfaces.
- False-alarm check on held-out undamaged test pads: test_real 0/28 flagged (max 2.79); test_real_v2 1/24 flagged (4%, max 2.97).
- The one false alarm is a Flexible 50A pad whose internal infill shows through the translucent contact face. Flexible 50A surfaces score highest on average (2.71, vs about 2.4–2.5 for PLA and grey resin).
- Undamaged scores sit in a narrow band (2.15–2.97), so real damage has to score clearly above about 3 to be separable. Catch rate is still unmeasured: no damaged prints photographed yet.
- Next: scratch/crack spare prints of each material, photograph them with matching undamaged pads, run evaluate_damage.py --set-threshold, then confirm on a separate session. If Flexible 50A keeps causing false alarms, build a separate Flexible 50A model.

### Three-stage pipeline in the demo, JSON and an HTTP API — 4 November 2026

- Moved detection, contact segmentation and PatchCore damage into one shared pipeline (`src/gripper_cv/pipeline.py`). The webcam demo, still-image JSON export and a new local HTTP API all use it, so they give the same results.
- Models now live in the project: `install_weights.py --activate v3` makes v3 (with its damage.pt and recommended confidence 0.75) the default. reviewed-v2 stays in `weights/` as a fallback.
- Webcam: `s` saves the current frame as JSON + source + overlay; `+`/`−` change the confidence live.
- HTTP API (`Start_inspection_server.command`, 127.0.0.1:8770): POST a photo, get the inspection JSON with the annotated picture inside. Every JSON now has a summary with a verdict (surfaces_ok / check_surface / no_pads...).
- Checked end to end with the v3 models on a real triple-pad photo: 3/3 pads, all stages ran. The damage stage in that check used a random-backbone stand-in, because the pretrained backbone cannot be downloaded in the assistant environment, so those damage scores mean nothing. 44 tests pass.
- Next: try it on the Mac with the real damage.pt, then photograph damaged prints to set the threshold.

### Retrospective checkpoint — 9 November 2026 (recorded 12 November)
- The preliminary report dated 9 November records a working image-processing pipeline: detection, contact-surface segmentation and a PatchCore-based anomaly-scoring component. This is a summary of the report, not a claim of additional experimental work on 12 November.
- Detector V3 detected 24/24 target pads in the second development batch at confidence 0.25, with two false detections and contact IoU 0.895. It performed less well on an earlier image batch; the second batch is not a fully independent generalisation test.
- Anomaly-model checks so far involve undamaged surfaces only. Damage detection sensitivity, laser reconstruction, strength prediction and independently validated replacement thresholds remain untested.
- Evidence: `FYP_Preliminary_Report_Komiljon_Kosimov_2026-11-09.docx` (snapshot as of 9 November; retained unchanged).

Source: https://chatgpt.com/library?file_id=libfile_4c56b50088e08191987da62752f9e54b&account_id=personal

### Scanning station fabrication and design — 12 November 2026
**Objective.** Create a repeatable bench fixture positioning a camera and Micro-Epsilon scanCONTROL laser profiler above a compact conveyor for gripper-pad surface inspection.

**Work/status.** Developed iterations of a compact gantry and base design during 11–12 November. The laser-cut two-piece 6 mm plywood base is now prepared. I have started printing the station's structural parts, with completion expected by the end of this week (estimate, not a verified completion date). Assembly, dimensional checks and loading tests have not yet been completed. Current design uses a two-column support and combined camera/laser bridge with height locking; the exact scanCONTROL model and mounting adapter have not yet been validated.

**Design changes and engineering lessons.** Iterations corrected gusset/base misalignment, internal socket obstructions, print-bed limitations, and the base's fit within the Glowforge work area. The base was changed from printed sections to interlocking plywood panels with underside reinforcement and wooden keys; the gantry remains 3D printed on the UltiMaker S5. Laser-cut and printed geometry is still subject to real fit, stiffness, and load tests. CAD and slicing files were AI-assisted: they must be checked and their physical performance measured.

**Evidence/design references.** V0.5 corrected gantry STL pack; V0.9 two-sheet Glowforge square-key base SVG; `FYP_ScanControl_Platform_CLEAN_3_FOLDERS.zip` as the consolidated design snapshot. Status of physical plywood base and printing is based on my report, not an independently inspected photo.

**Immediate checks on completion.** Inspect print defects and dimensional tolerances, bolt fit, planar stiffness and deflection, camera line of sight, scanner working distance, dummy-load behaviour, vibration and laser-safe mounting. Do not place the laboratory scanner on an unverified printed support.

Source: https://chatgpt.com/library?file_id=libfile_4c56b50088e08191987da62752f9e54b&account_id=personal

### Conveyor requirements, integration and validation plan — 12 November 2026
**Design objective.** Find a ready-made or custom 20–30 cm conveyor (about 200–300 g specimen payload) that moves smoothly and consistently beneath the fixed laser line. A rigid flat platen and a low-stretch smooth belt are preferred to limit out-of-plane sag, surface waviness, belt seam steps and motion-induced measurement error. The desired speed is adjustable; ~5 mm/s is only a trial value, not a locked specification.

**Alternatives under consideration.** (a) Buy a miniature conveyor with documented low-speed capability and, ideally, encoder/servo/stepper feedback; (b) fabricate a prototype using a yellow TT gearmotor, printed rollers/tensioners and rigid belt deck. The TT motor is an initial low-cost option, but PWM alone does not prove true constant speed; stiction, gearbox backlash, ripple and load response could introduce speed variations. One motor is preferred over dual drive unless testing shows otherwise. Neither option has been selected or validated.

**Acquisition and synchronisation.** The camera will locate/centre a specimen relative to the scan line; the conveyor will position and transport it. The scanner acquires sequential X–Z profiles while the object's movement supplies Y. For a nominally constant speed, profile spacing is approximately `delta_y = belt_speed / profile_rate`. Measured encoder displacement or scanner-supported position triggering is preferred if speed varies. Verify the actual scanCONTROL model, scan rate, triggering interface, SDK/data format, cable route and workstation compatibility. Calibrate actual travel, velocity ripple, motion settling, camera-to-belt geometry, and camera-to-scanner registration; never treat PWM command as measured mm/s.

**Proposed ordered work packages (not completed results):**
1. Finish and assemble gantry; verify alignment, structural stiffness and scanner-safe mounting with a dummy load.
2. Choose/buy or build a belt. Check supported payload, flatness under the laser line, belt runout, seam effects, vibration, acceleration/jerk and speed repeatability with multiple runs.
3. Validate scanCONTROL standalone with calibration/reference samples, known scan spacing and repeated scans; record uncertainty and distinguish print texture from damage.
4. Integrate laptop + CV camera + motor controller + scanner: object localisation, move/stop/scan command sequencing, timestamps or encoder positions, data logging and failure handling.
5. Process RGB imagery and X–Y–Z geometry; register regions; quantify surface scratches/cracks and uncertainty; relate features to material type, specimen ID and CAD model. A surface profile cannot establish hidden crack depth by itself.
6. Build an experimentally calibrated condition or holding-strength estimation method, including a review/uncertain class where evidence is weak. Freeze any thresholds before independent validation.
7. Design and run controlled mechanical/grip-strength benchmarks with a repeatable clamp/gripper fixture, measured normal force and slip/pull-out load. Compare estimates against measured outcomes across held-out specimens, repeats, materials and damage severities; report errors and limitations.

**Key unknowns/challenges.** Unknown scanCONTROL model and laser safety controls; unverified scanner weight/mounting; conveyor purchase/drive decision; actual belt flatness and velocity ripple; physical print and joinery stiffness; how material properties, original grooves and scratches affect actual grip force; test fixture and force measurement method. No laser surface scans, synchronised conveyor runs or load-strength validation have yet been reported as completed here.

**Next checkpoint.** End of the week of 12 November: inspect completed station prints and assemble only after dimensional checks; schedule a scanner access/safety review; decide a conveyor procurement/prototype route. Later milestones are dependency-driven, not agreed deadlines.

Source: https://chatgpt.com/library?file_id=libfile_4c56b50088e08191987da62752f9e54b&account_id=personal

### Camera/conveyor scan-planning foundation — 13 November 2026

- Added `gripper_station` beside the existing vision package, with planar calibration and independent check points, full-body physical extents, image-leftmost coordinate, forward positioning and slow scan travel with acceleration/deceleration clearance.
- The provisional camera-reference-to-laser offset is 100 mm. Every committed dimension/scale is illustrative and the example configuration is explicitly uncalibrated. Planning rejects clipped pads, multiple pads, resolution mismatch and out-of-range travel/width.
- Added stationary camera/photo/inspection-JSON entry points, a fully synthetic profile exporter with run manifests, and separate bounded live conveyor commissioning tools. The scan workflow does not drive hardware; the live scanCONTROL SDK backend remains pending.
- Added Arduino Uno/TB6600 firmware with bounded pulse counts, a discrete speed ramp, ACK/DONE protocol, STOP, duplicate-command rejection and a heartbeat watchdog. Emitted pulse count is not measured belt position.
- Checks: 56 Python tests passed with a canonical temporary directory and localhost permission for the pre-existing HTTP tests. C++ host checks passed for the actual firmware sketch; Arduino Uno compilation passed (6,786 bytes flash, 493 bytes global RAM). Existing v3 weights detected one pad in a sample image and its silhouette produced a simulation-only physical plan using an illustrative mapping. No camera hardware, serial motion or scanner acquisition was exercised.
- Manufacturer documentation confirms software control/profile access for the 2700 through a sensor-specific SDK/DLL. The physical unit's FireWire/Ethernet option and compatible host/SDK still need identifying; native macOS/modern SDK compatibility is unverified.
- Next: measure pulses/mm and loaded repeatability, validate the camera mapping at the actual pad plane, identify the scanner interface and obtain a working matching SDK example before implementing live synchronised acquisition.

### Conveyor progress and V7 gantry design — 13 November 2026
Consolidated from the dated Eternal records on 15 November 2026; these are recorded progress reports, not a new physical validation.

- Got Roger Dixon's borrowed conveyor moving after restoring its original TB6600 switch configuration. TEST, RUN 200 and RUN 400 worked. This supersedes the open buy/build decision in the historical 12 November entry.
- For a target of 5 mm/s, calibration trials produced recommended rates of 184.1, 178.8 and 183.5 pulses/s. A delay between sending the serial command and belt motion still needs accounting for. These reported trials do not establish loaded speed repeatability or scanner synchronisation.
- Consolidated the base-free station into the V7 CAD package: existing printed columns, V6 plinths/crossbars, V3 top bridge, a light camera clamp, and scanCONTROL 2700/100 fit-check plate and metal template. The later print jobs use UltiMaker 3; the S5/plywood arrangements above remain historical snapshots.
- The roughly 850 g scanner requires rigid bench-anchored metal support; the printed frame and fit-check plate are not evidence that it can safely carry the scanner. Mechanical fit, loaded alignment, laser acquisition and integrated repeatability remain unverified.

Sources: [conveyor operation](https://plans.eternal.uz/#library&record=6af7198ee3b5d73302734f06); [reported calibration trials](https://plans.eternal.uz/#library&record=6af72482e3b5d73302735511); [V7 design record](https://plans.eternal.uz/#library&record=6af73e19e3b5d73302736125).

### Complete datasets collected into the repository — 15 November 2026

- Added all 600 synthetic images, 100 first-batch real photos and 98 second-batch real photos with full COCO/RLE annotations, three instance-mask sets, metadata and frozen splits. These are the prepared training images; no new image resizing, training or label editing was performed.
- Preserved the first reviewed archive's bytes after checking its annotations and mask pixels against all 100 approved saved reviews. Re-exported the second batch from all 98 approved saved reviews with the existing editor; its local source folder still had older draft labels. Current reviewed datasets contain 374 and 221 COCO annotations respectively; synthetic contains 1,648.
- Retained both draft-label histories, all saved review states, batch-2 collection metadata and original synthetic STL/background assets without duplicating the source photos.
- Added a dataset guide, source provenance, catalog, per-file SHA-256 inventories and a full-dataset validator. All 798 images and 2,243 COCO annotations passed decoding, image-hash, ID/nesting, exact mask/RLE, area/box, review-flag and split-list checks. Supporting data is also inventoried. Existing 56 regression tests passed.
- Dataset/supporting file payload is about 354 MB before Git compression; all individual files are below 3.3 MB, so no LFS setup is required. Temporary archives, caches, generated mixed data, weights and credentials remain local.

### Local inspection studio — 16 November 2026

- Added a local web server and unified Observe → Position → Scan → Review dashboard, with Eternal's charcoal/gold palette, fine rules, staggered reveals, reduced-motion support and an animated station schematic. Buildless HTML/CSS/JavaScript assets stay in `web/studio/`; coordination, HTTP transport and profile analysis stay in `gripper_station`.
- Camera and uploaded-frame actions use the existing active CV pipeline, including PatchCore when installed. Added continuous camera detection, exact-frame Capture & hold, raw/overlay views and persisted vision-only source/overlay/JSON bundles.
- Added asynchronous bounded Arduino commands, discovered-port connection, watchdog-compatible stop/cancellation, busy guards and calibration limits. Hardware positioning requires a stationary camera capture less than 30 seconds old and measured camera/belt configuration; every move invalidates the plan. Hardware progress is explicitly estimated and belt position remains unmeasured without encoder feedback.
- Added full simulated cycles, normalised JSON/JSONL/CSV scan imports, orbitable surface/height-map/profile views, valid-sample and missing-sequence analysis, height statistics, plane RMS where physical coordinates exist, saved-run reopening and ZIP exports. Imported data is not automatically registered to the camera image; simulated pad statistics use the illustrative camera envelope.
- Direct scanCONTROL acquisition remains pending the unit's sensor-matched SDK. The UI explicitly marks it unconnected, disables automatic hardware scanning and never substitutes simulated profiles for a physical scan.
- Validation: all 79 Python tests passed, including local HTTP/security checks, simulated camera hold, serial cancellation/faults, stale-capture rejection, exact export contents and interrupted-run handling. JavaScript syntax and diff checks passed. Browser checks exercised actual installed v3/PatchCore inference, a complete simulated cycle, all scan views, setup, mode gating, Stop and a small test CSV import. The layout was observed at both 1280 px and 441 px wide; the narrow layout had no horizontal overflow. Physical camera/Arduino movement and scanner acquisition were not exercised.

### Studio simplification and stop-line positioning — 16 November 2026

- Replaced the decorative dashboard with solid Plans charcoal/gold surfaces, locally bundled Font Awesome icons, and Control / Scan & results / Saved runs / Calibration tabs. Manual movement, devices and detailed measurement/configuration notes are collapsed by default.
- Added exact-frame selection of two belt-side marks, mapped through the existing camera calibration. Saves a clearance before the line and a positioning tolerance; camera mapping changes invalidate the marks. Two points do not replace plane calibration or measured pulses/mm.
- Added faster bounded approach with a verification window, smaller slow corrections and fresh camera checks after movement. Lost frames/detection, no visual progress, excess travel/corrections or a past-boundary pad block further positioning. A new capture clears previous position verification. Pulse counts round down toward the target.
- Scan planning checks steady-speed acceleration run-in before measurement, then covers the full detected pad length and margins. A scan preview after positioning does not repeat the approach. Direct scanCONTROL acquisition remains unconnected pending the matching SDK.
- Validation: 92 Python tests passed, plus JavaScript syntax and diff checks. Browser checks used the installed v3 models, selected and saved two marks, positioned in simulation, ran the scan phase and checked all three scan views. The 441 px layout had no horizontal overflow, the body background was solid #222 and the browser reported no warnings/errors. No physical device was moved; clearance, stopping behaviour and repeatability still need loaded lab checks.

Continuation: import measured camera/belt calibration, register the marks on the fixed camera's held frame and validate repeatable stopping under load. Then integrate a verified scanCONTROL SDK example and synchronise acquisition with the steady scan window. Restart an already-running Studio server to load the new backend; local settings and runs remain under its selected output directory.

### Condition assessment and force-capacity algorithm research — 16 November 2026

- Researched existing methods for combining material properties, CAD, measured surface damage and functional capacity. Saved the primary-source shortlist and staged experiment plan in `docs/condition-assessment-methods.md`.
- Distinguished force at first slip from structural deformation/fracture/tear limits. Recommended constrained scan registration and reference-surface damage features, then a controlled pull-out experiment with measured preload and a specified counterpart surface. GPR/simple-regression comparisons follow once force labels exist; soft-contact and material-specific FEA provide mechanics baselines/extensions.
- Found a directly relevant printed-polymer study using the Equivalent Material Concept with a J-integral failure criterion on notched PC/nylon, plus soft-finger friction-limit models, RGB–3D anomaly fusion and uncertainty methods. These are methodological precedents, not force calibrations for our specimens.
- Audited the existing code: PatchCore and descriptive scan analysis are present; CAD registration, scratch metrology and validated force prediction are not. No force predictor, solver, dependency or simulated force labels were added. Research links and local document references were checked; runtime code was unchanged.
- Next: obtain repeatable physical reference scans and paired force tests for one geometry/material/load case; retain complete scan data around the analysis region, specimen provenance, force traces and independent held-out specimens.

### Gantry V11: taller risers and camera/laser layout — 14–16 November 2026

- Committed the V7 station CAD package (14 November): printed columns, plinths, crossbars, top bridge, camera clamp and a scanCONTROL 2700/100 fit-check plate.
- Redesigned the frame as V11 (16 November). The camera sits above the belt's transverse centreline and the scanner is offset towards the right support. Two 120 mm riser modules per side add 240 mm, putting the upper mounting holes about 495 mm above the worktop. This is needed because the scanner measures at a 350–450 mm standoff and a pad top sits about 95 mm above the worktop.
- Committed the full V11 CAD archive (STL/STEP) with an importer that checks the archive hash and skips unchanged V7 parts. The printed dowels only align the risers. The roughly 850 g scanner still needs its own anchored metal load path.

### Gantry V12: one-piece lower stands — 17 November 2026

- Replaced the stacked 50 + 120 + 120 mm lower sections with one 290 mm part per column. It keeps the original 94 × 92 mm foot, the same elevation (bridge top 528 mm) and a flush joint to the original column. Fewer joints leave fewer places for misalignment and play.
- The crossbar sockets are built into the new part, with the rods moved in to 60 mm spacing, Ø4.4 mm pin bores and M5 through-bolts on the original bolt centres. Both lowers print upright together on the S5 (208 × 92 × 290 mm). Fit coupons are supplied for checking the rod ends and pins before the full print.

### Preliminary report revised — 17 November 2026

- Revised the preliminary report to the conveyor-based camera and laser station: scanCONTROL 2700/100, the V12 lower stands and the station software. The result was nine pages and 1,661 main-text words. Validation was still planned as controlled first-slip tests; this was replaced later (see 26 November). Earlier versions kept.

### Station printed and assembled — 19 November 2026

- Printed the station parts (about three to four days of printing) and assembled the frame over the conveyor. Tuned and ran the belt for this setup and completed the height and setup checks. Next step: test the station with the laser profiler.

### Supervisor meeting, risk assessment and assembly pins — 20 November 2026

- Supervisor meeting with Edd (09:00). Asked for access to the laser profiler: the other prerequisites (station, conveyor, camera pipeline) are in place, and the laser is now the bottleneck.
- Revised the risk assessment after the discussion with Edd, for a fixed scanCONTROL 2700/100 over the conveyor. It covers laser exposure, optical aids, unexpected activation, the conveyor, the mounting, electrical hazards and access. Laser class 2M is provisional until the label on the physical unit is checked.
- Designed a 20-piece pin set for the V12 frame, sized from the hole sections of the actual STL files with 0.20 mm nominal radial clearance. It has eight stepped column-mount pins, four lower-bar pins, four bridge-splice pins and four platform-to-column pins, plus two optional seam dowels. A one-of-each test print comes first. The pins locate parts; clamping stays with metal bolts.

### New specimens and a field-test mode in the phone app — 23 November 2026

- Started printing another batch of gripper pads from the same models.
- Sourced five additional fingertips with established contact geometries:
  - two GS_Rough textured tips and two GS_Pincher triangular tips (E. Lieker, CC BY-NC-ND 4.0);
  - one MAGPIE finger (Correll Robotics Lab).

  They are placed rigidly with no change to any contact surface, and the textured pair is extracted as its own print file. No model has seen these designs, so they are kept back as a future independent test.
- Added a fixed-mount field-test mode to the Android app:
  - Specimen ID and known condition are recorded before inference, and the original 12 MP photo is saved before analysis.
  - Full three-stage inspection runs on the Mac. Model hashes and thresholds are locked for each session.
  - Every attempt is exported, including misses and exclusions.
- Built it as a standalone APK so it cannot disturb the original capture app or its data.

### First conveyor field test at about 43 cm — 24 November 2026

- Field Test 0.4.2 added connection checks and a saved specimen picker. 0.5.0 added the phone as a camera source for the station software, calibration tools and a trial log.
- Results on 37 photos (50 planned) of intact pads, v3 at confidence 0.75:
  - Pads were detected in 22 photos (59.5 %); the other 15 had no detection.
  - PatchCore raised 2 false alarms among the 22 scored surfaces. One came from a contact mask far smaller than the pad, the other was a Flexible 50A face.
  - A separate CPU rerun reproduced every detection.
- Diagnostic against draft boxes: input 1280 at 0.75 matched 34 photos with no extra boxes, against 22 at 768. Draft boxes are not reviewed labels, so this only motivated the next test.
- Added review tools for field-test ZIPs, so phone sessions can be checked against reference labels.

### Conveyor field test at 35 cm — 24 November 2026

- Lowered the phone to 35 cm above the belt (the scanCONTROL 2700-100 working distance) and photographed the same specimens again, plus 3 repeat views of PLA P01–P03 and 10 negatives (station parts, no pad). I scratched Flexible 80A v2 P01–P03 before capture; all other pads were intact. The app session stored a placeholder specimen on every photo, so I applied identities by capture order (contiguous trial index, increasing timestamps) after checking the photo sequence. My first written plan had the order wrong by three photos; the photos themselves settled it. Photo 19, registered as grey resin P10 in both batches, turned out to be a curved, perforated part that is not one of the target designs (the grey resin P10 in the training photos is a plain V-groove block), so I treat it as a non-target photo: 36 physical specimens, 39 pad photos, 11 non-target photos.
- Ran the unchanged models at detector input 768, 1024 and 1280, confidence 0.75, segmentation and PatchCore thresholds unchanged. Against draft boxes (my review still pending), 768 matched 38/39 pad photos with 2 extra boxes; 1280 matched 39/39 with 8 extra boxes. Every extra box was on fixed station hardware at the lower-left of the belt frame or its left edge, never on the negative objects. A fixed belt region would remove them, but I found that after seeing these results, so it has to be tested on new photos. The out-of-catalogue part in photo 19 got no box at any size, even at confidence 0.25, which is the right outcome for a non-target object.
- Of the 36 target specimens, batch 1 at about 43 cm detected 22 at 768; this batch detected 35 at 768. Height, framing and session all changed, so I cannot attribute this to height alone. The clean comparison is the three input sizes on the same photos: larger inputs added little recall here but more false positives, so I am keeping 768, the frozen operating point. This choice is informed by this batch, so it still needs confirming on fresh photos.
- PatchCore flagged 2 of the 3 scratched pads (P03 scored 2.69, below the 2.87 threshold) and 3 of about 34 intact surfaces, all Flexible 50A, as before. Within Flexible 80A v2, two damaged pads scored above all five intact ones. Three damaged specimens are a calibration pilot, not evidence of sensitivity; I kept the stored threshold. One Flexible 50A contact mask was far smaller than its body, so its score is excluded as untrustworthy.
- Median three-stage inference on the Mac was 118 / 124 / 131 ms per photo at 768 / 1024 / 1280. A first sequential run gave misleading times because of order effects, so I re-measured with sizes interleaved and repeated.
- Next: review and correct the draft boxes/outlines in Studio (contact faces must be redrawn), then recompute precision/recall and IoU from my labels only. [Data, review steps and commands](field-test-35cm.md); [results](../results/field_test_2026-11-24_35cm/SUMMARY.md).

### Station calibration and positioning pilot plan — 24 November 2026

- Wrote a bench procedure for the lowered mount: camera mapping on the pad-top plane with 9 fit and 8 independent check points and an acceptance limit fixed before fitting; belt scale from 3 pulse counts × 3 runs, then 6 validation travels measured on a pad to expose slip; stop line with tolerance and clearance set from the measured errors. [Procedure](integration/station-calibration-procedure.md).
- The existing move command needs a belt scale before it will move, and the firmware watchdog stops hand-typed serial commands, so added a bounded pulse-count tool, printable corner targets with sub-pixel picking, a seeded random run sheet for a 40-run pilot (10 designs × 3 placements + 2 textured specimens × 5 placements) and an analysis script for the exported Trials CSV.
- No hardware results yet: calibration and the pilot still have to be run on the bench. A 40-run pilot can show feasibility and failure modes for this setup only; runs of the same specimen are repeated measures.
- Moved field-test label review out of Studio: Studio's Field tests tab is removed, and the 35 cm batch is reviewed in the label editor I already used for the training photos (draft masks preloaded; the condition is shown per image). Re-scoring reads the editor's export directly. Studio stays focused on the station: camera, conveyor, calibration and trials.
- Made calibration mostly automatic: a printed checkerboard replaces hand-measured points. The camera mapping is fitted on half the corners and checked on the other half, with one ruler reading of the print scale. Belt pulses/mm is measured by the camera tracking the board over known pulse counts, then checked with two ruler readings on a pad. Studio now records the signed camera stop error for every run (previously the gap was clamped at zero, which hid overshoots); a ruler checks every 4th run. The ruler readings are what make the camera-based numbers defensible, so I kept them. [Quick guide](integration/quick-calibration.md).
- Camera calibration on the bench: phone stream 960 × 1280 at 35 cm, checkerboard taped flat on the belt, 100 mm print bar measured at 100.0 mm, pass limit fixed at 1.0 mm before fitting. 63 corners detected; mapping fitted on 32 and checked on 31 different corners: check error max 0.27 mm, RMS 0.11 mm (about 0.30 mm per pixel). Verified only inside the board area and on the belt plane; pad-height parallax is measured later by the ruler spot checks. Added an Auto-calibrate camera button in Studio so another camera can be calibrated the same way in one step.
- Added belt-scale calibration to Studio: the camera measures each of about ten known pulse moves from the checkerboard (fit), and 2–3 ruler-measured moves of a pad check it independently. I chose the camera for the fit because averaging 63 corners leaves the 100 mm print-bar reading (about 0.25%) as the main limit, against about 1% for a single ruler reading over 50 mm; the ruler checks test whether that holds on the real belt. Speed needs no separate calibration: it follows from the Arduino pulse rate divided by pulses/mm.
- First camera-measured belt calibration: 9 moves (10/20/30 mm × 3) gave 147.29 pulses/mm (fit residual max 0.32 mm, RMS 0.17 mm; run-to-run scale spread 0.9%). This disagrees with the 182 pulses/mm I had from an earlier test by about 24%, so the ruler checks decide which is right before any trials. The run finished but Studio refused to save it (a config-save guard blocked the calibration's own result); I saved the same nine measurements through the belt route and fixed the guard. Speeds are now capped at 80% of the 2000 pulses/s firmware limit (about 10.9 mm/s at this scale). Added a five-step Setup card (camera, Arduino, one-click camera + belt calibration, ruler check, stop line).
- Ruler check of the belt scale: a 30.0 mm commanded move measured 30.0 mm on a pad (reading resolution 0.5 mm), confirming 147.29 pulses/mm; the earlier 182 was not a belt scale. The stop-line check had demanded marks square to travel within about 0.1 deg, which nobody can click across the belt; two hand-clicked marks differed by 5.3 mm over 274 mm (1.1 deg). The line now sits at the mean of the marks and the clearance must cover camera error + tolerance + half the tilt; tilts above about 3 deg are still refused.
- Positioning trials made quick: one press (or auto-start) captures the placed pad, starts the trial, positions it at the line and records the trial with the signed camera stop error, failures included. Auto-start arms on an empty belt (boxes seen then are treated as fixed station parts), starts when exactly one new pad has stayed still for about 2 s, and waits for the belt to be cleared before the next run; Stop also switches it off. Live stop-error statistics (bias, MAE, RMSE, SD, max) and motion success update after each run. Detections in quick runs are auto-matched (the single detection is assumed to be the pad); the saved frames allow checking later.
- First quick run refused the move: the camera mapping's usable area had been set to the checkerboard's area only, so a pad at the top of the view and the stop line near the bottom were both "outside the validated ROI". The usable area is now the whole frame (minus 10 px), and the checked board area is stored separately as the verified region; outside it the plane mapping is extrapolated, which the stop-error checks test. That first trial (P01, 17:48 UTC) is a setup failure before this fix and is reported separately, not as a positioning failure. Refused moves are now recorded as "not attempted" with the reason.
- Second quick run (P01, 17:51 UTC) was refused with "pad exceeds the usable laser line": the scanner's usable width was still the example value (−40 to +40 mm in an old coordinate frame). The laser line width is not measured yet, so for positioning the usable width is now the belt between the two stop-line marks (−67.7 to +143.4 mm here), marked as unmeasured for the laser. This is the second setup failure before positioning was actually attempted.

## 25 November 2026

### Real batch 3 prepared for labelling

- Checked that all 798 earlier images (600 synthetic, 100 + 98 reviewed real) are in Git and still validate against their hashes and masks.
- Combined both conveyor field sessions from 24 November into `data/real_v3`: 87 photos (37 at about 43 cm, 50 at 35 cm), 75 pad photos of 36 physical specimens plus 12 non-target photos (station parts and the out-of-catalogue perforated part). Prepared like batch 2 (1536 × 2048), with batch, specimen, material, condition, camera height and original hash on every image.
- Drafts: 72 model drafts confirmed by an independent classical threshold draft, 3 classical drafts with contact faces to redraw, 12 empty non-target photos. Fixed two classical-draft faults found while checking every draft (belt ending inside the frame; a wide pad splitting the belt rows) and stopped one known undersized model mask from being used.
- Split proposal: group by physical specimen (each pad appears at both heights), stratify by material, about 25% of specimens for test and 4 for validation, fixed before training. A random photo split would leak the same pad into train and test. The same pads appear in earlier batches, so a batch 3 test measures the station setting, not unseen pads; that needs fresh prints. [Dataset and split notes](real-v3-dataset.md).
- Froze the batch 3 split before training (seed 20261125): 24 pads / 59 photos train, 4 pads / 9 photos validation, 8 pads of 8 different designs / 19 photos test, with non-target photos grouped by object.
- Collected the earlier model versions for a like-for-like comparison: synthetic baseline, reviewed-v2 and v3 are on this Mac (fingerprints recorded); the first mixed model is only on Google Drive. PatchCore has one version so far; a rebuilt memory bank with station photos is planned. [Model versions](model-versions.md).

### Real batch 3 reviewed — 25 November 2026

- Reviewed all 87 batch 3 images in the label editor: 75 pads (one, Flex50 P03 at 43 cm, with no visible contact face) and 12 non-target photos. I changed 30 body outlines and 54 contact faces relative to the drafts; the images are byte-identical to the prepared ones. Stored as `data/real_v3_reviewed` with the frozen specimen-grouped split (59 / 9 / 19); the dataset validator now checks 885 images.
- All model versions (synthetic baseline, first mixed, reviewed-v2, v3 and the PatchCore model) are now in the repository with their fingerprints, so every comparison can be rerun from GitHub alone.
- Decided to test the models on a fresh session at the station instead of on held-out batch 3 photos: a new session is more independent than photos from the same sessions, and it lets all three models be compared on identical photos. The 19 provisional test photos therefore joined training (78 batch 3 training photos); the 9 validation photos stay out, for checkpoint and threshold selection only. The original assignment is recorded, and the existing models were evaluated on those 19 photos before the change (they never trained on them).
- Compared all four existing versions with one protocol on this Mac (`results/model_comparison/COMPARISON.md`). At the station operating confidence 0.75, v3 had precision 1.00 / recall 0.88 on the 19 station photos, while the synthetic-only baseline found the pads but added 20 false boxes. At 0.25 every version boxed station parts, which is why the operating point matters. v3's batch 1 numbers reproduce the original Colab run to three decimals.
- Prepared v4 training for Colab: one 439 MB bundle (code, four datasets, starting model) and a notebook with v3's exact recipe, so only the data changes. Checked end to end on the Mac with one epoch before using GPU time.
- PatchCore memory bank now skips any photo recorded as damaged; the three scratched Flexible 80A v2 photos are excluded by name.
- Built PatchCore v2 with the station photos (179 undamaged faces, scratched pads excluded). It no longer flags the scratched Flexible 80A v2 pads (2.74 / 2.73 / 2.33 against a 2.858 threshold) although it separates them from the same pads intact more widely than v1. The single all-material threshold is set by the noisiest undamaged faces (translucent Flexible 50A). Kept v1 as the default; per-material thresholds need scratched examples of every material and a separate test session.
- Report four model versions: synthetic baseline, reviewed-v2, v3 and v4. The "first mixed" model is excluded because it was trained on unreviewed draft labels; it is no longer in the repository's weights or comparison.
- Gave every pipeline version its own stage 3, built only from the data that version's detector and U-Net were trained with (synthetic; batch 1; batches 1–2; batches 1–3), with identical settings. On 52 intact hand-held test faces and the 3 scratched pads (none in any memory bank), intact false alarms went 12 → 17 → 1 → 1 and scratched pads flagged 0 → 2 → 2 → 0. Adding Flexible 50A in batch 2 is what removed the false alarms. The batch-1-only bank flags every translucent face. Version 4's miss of the scratches comes from its single threshold, not from poorer separation of these pads from their intact state.
- Checked whether v4's PatchCore had a scoring fault: re-scoring the original 35 cm figure's 37 surfaces with v3 reproduces every saved score exactly, so the scoring is consistent. With the same masks, v4 scores 32 of the 34 undamaged surfaces in-sample (they are in its memory bank) at about 1.5–2.6, while the three scratched pads, never in any bank, score 2.36–2.78. That is above every intact Flexible 80A surface but below the 2.86 threshold. The figure (`results/patchcore_comparison/score_by_material_v3_v4.png`) marks in-sample points hollow; only the fresh session can show whether the wider gap holds on unseen intact pads.
- Checked where v4's PatchCore looks on the three scratched pads (`results/damaged_pads_review/v4_heatmaps.jpg`): all scratches lie inside the scored contact area. P01 and P02 (dense scratches) are flagged at the new operating point; P03 has very fine, faint scratches and scores 2.38. PatchCore resizes the whole contact face to 256 × 256 pixels, so a hairline scratch about 2 pixels wide in the photo shrinks to about 1 pixel and is barely represented. A higher-resolution PatchCore is the most direct way to stop missing light damage.
- Set a v4 PatchCore operating point of 2.72 (90th percentile of the 55 held-out undamaged scores) beside the stored 2.86 (their maximum). On existing unseen data it flags 2 of 3 scratched pads and 8 of 52 intact faces (15%). It is a calibration choice made after seeing the scratched pads, so it must be confirmed on the fresh station session. An eye-fitted 2.30 would have flagged 71% of unseen intact faces.
- Tested a higher-resolution PatchCore for v4 (512-pixel crops, all patches before the coreset). It lifts P03's faint scratch (2.33 → 2.53) but also widens the intact scores (maximum 2.87 → 3.14), so its own threshold rises and it flags fewer scratched pads at either threshold rule. Kept the 256-pixel model; resolution alone does not separate a faint scratch from the natural variation between intact faces.
- Rebuilt the synthetic baseline's PatchCore without the patch cap so all four versions follow the same rule; its results did not change (12/52 intact false alarms, 0/3 scratched pads flagged).
- Drew a flowchart of how the station turns camera pixels into motor pulses (`docs/integration/positioning_flow.png`) and a score-by-material figure for all four versions on the 35 cm session.

### v4 trained — 25 November 2026

- Trained v4 on Colab (T4, run `v4_20261125_211111_521623`) with v3's recipe; only the data changed (batch 3 station photos added). Fingerprints match the run record, and the bundle hash matches the one I uploaded. Validation selected confidence 0.75 again (precision 1.00, recall 0.86 on 23 validation photos).
- On the two hand-held test sets, which no version trained on, v4 matches v3 (batch 2: precision and recall 1.00 at 0.75; batch 1 recall 0.62 versus 0.59). Adding station photos did not cost hand-held accuracy. I did not score v4 on the earlier station photos because they are in its training data.
- Installed v4 as the live Studio model and ran the full pipeline on the 35 cm photos as a smoke test (runs end to end, heat maps drawn; in-sample, so not a result). Added `--model-dir` to the field-test analyser so one set of photos can be run through each version, and wrote the plan for tomorrow's station session (`docs/station-session-2026-11-26.md`).

## 26 November 2026

### Station software made tolerant of real setup errors

- The paper, the camera and the belt were never exactly square to each other. Instead of asking for perfect alignment, the belt calibration now measures the belt's true travel direction from the board's own motion and rotates the camera mapping onto it; the stop distance is computed against the tilted stop line itself (no extra clearance for tilt); and, given the camera height and pad thickness, the camera position is estimated from the mapping to correct the parallax of the pad's top edge. Pad thickness varies between designs, so the practical rule is to mount the lens roughly above the stop line, where that parallax vanishes.
- Found and fixed a bug that silently restored old calibration: marking the stop line (and Save settings) wrote back the whole settings copy taken when the frame was held, replacing a belt scale measured in between. Both now save into the live settings.
- The page reported "server disconnected" for display errors and single slow refreshes; the server could also fail to send its status when a value was not finite. Fixed both, and every Studio error now goes to a log file.
- The phone app's station stream could stick at "Connecting" after any failed exchange (in-flight flag never cleared). Fixed; the stream button now starts the preview itself, and the flash falls back to Android's own torch.
- Arduino: macOS intermittently refuses the CH340 port on first open (errno 22); the connection now retries. The move acknowledgement window was 1 s and could be missed because of stale replies; it now clears the input and allows 3 s.

### Camera-guided positioning: 20 pads

- First runs showed that over the ~240 mm approach the belt travels 1.4-5.3 mm further than commanded (mean +1.5 %), so a fixed 5 mm stop-short margin let pads pass the target. The approach now stops short by max(5 mm, 4 % of the distance) and learns the travel ratio from earlier pads.
- Added reverse to the firmware (new command, same limits and watchdog) and to Studio: a pad past the target is backed off 3 mm beyond it and re-approached forward, so every stop still ends on a forward move and belt slack is taken up in one direction. The first live reverse (A06) finished at +0.05 mm.
- Runs Studio marked as failed still had a camera frame after their last move; re-measuring every run from those frames reproduced Studio's live values exactly on all completed runs, so the final position of every pad is known. Result over 20 pads (5 per material): all 20 stopped before the stop line; 12 within ±0.5 mm of the target; the overshoots past the target (0.6-1.3 mm, still 0.7-1.4 mm before the line) all came from the original software. B01 (translucent Flexible 50A) gave a camera value 5.6 mm short that the operator saw was a detection error; B05 hunted for the same reason. Two runs typed as B01 were B05 (operator correction, recorded in the table).
- The per-pad ruler readings were not recorded, so there is no independent check of the camera's stop values for this session (operator's estimate of the real gaps: about 0.5-2.5 mm before the line). A list offered as ruler values was identical to the camera values and was not used.

### Calibration repeatability: 10 runs

- Ten full calibrations (camera from the checkerboard, then the belt scale) back to back: belt 148.18 ± 0.32 pulses/mm (SD 0.22 %, about 0.5 mm over a 240 mm approach); camera check error 0.19-0.30 mm; measured belt direction within ±0.05° of the corrected axis. The calibration now carries the board back by reversing instead of asking for it to be moved. No ruler checks in this series.

### All four CV versions on a new session (26 photos)

- 26 new 12 MP photos at the station: 18 single pads (three scratched Flexible 80A), two photos with two pads, an empty belt, three non-pad objects and two objects not named by the operator. All four versions, all three stages, confidence 0.75: v4 found 21 of 22 pads with no false boxes; v3 20; the synthetic baseline 19 with two boxes on station hardware; reviewed-v2 17. B01 was missed by every version. Damage: v3 flagged all three scratched pads, v4 two (A03's faint scratch scores just under its threshold); every false alarm was on translucent Flexible 50A. The two unnamed objects: no version calls photo 22 a pad; photo 23 is called a pad by the two earlier models and rejected by v3 and v4. v4 has seen these physical pads in training (different photos); the others never saw the station.
- Prepared the 26 photos for the label editor with v4's outlines as drafts, so body and contact accuracy can be scored for every version after review.

### Record keeping

- Copied the day's raw station data out of the git-ignored `outputs/` into `results/station_2026-11-26/` (trials, frames they refer to, calibration history, settings, log).
- Trials stored only a fingerprint of the station settings, so after the evening recalibrations the positioning re-measurement can no longer be repeated from raw files (the published table was computed before them). Every trial now stores its full settings and every calibration entry stores the camera mapping.
- Merged the repository logbook and the Eternal copy into this one chronological logbook, and filled the 14–24 November gap (gantry V11/V12, station assembly, the 20 November meeting and risk assessment, new specimens, the field-test app and the 43 cm test) from the dated notes and commit history.

### Preliminary report revised — 21–26 November 2026

- Rebuilt the preliminary report in the Canvas template, keeping every section within its limit: 1,982 main-text words (abstract 149, introduction 494, literature 242, design 236, methods 499, results 237, conclusions 132; results and conclusions with captions 369 of 450).
- Redrew every figure in one style at its printed size (Arial, at least 10 pt; every graph and photo panel at least 6 × 6 cm): orthogonal system diagram, station CAD with a section through the camera holder, synthetic and real training labels, a to-scale inspection sequence with the firmware's speed ramps, calibration and positioning, and the conveyor damage test.
- Changed the validation plan in the report from slip tests to load-capacity prediction from measured damage and CAD, checked on a robotic arm. Added the recall-first argument for the PatchCore threshold: a missed defect costs more than a false alarm, which only prompts a second look.
- Checked the novelty statement against the literature (closest prior work: Ocado's indicator-layer wear patent, which needs specially made pads) and verified every reference DOI on Crossref.
- Replaced the 20-run timing calibration (36.4 pulses/mm, most likely from an earlier driver microstep setting) with the camera calibration confirmed by ruler (147.3 pulses/mm) and the ten-run repeatability result (148.18 ± 0.32 pulses/mm).
- Results now cover the four-version model comparison, the 20-pad positioning trial (camera-measured; ruler checks still needed) and the scratched-pad tests. The 26 November session is reported as counts only until its labels are reviewed.
- Current report: `outputs/preliminary-report-2026-11-21/`; earlier versions in `previous/`. Still to do before 7 December: review the 26 November labels so all four versions can be scored for IoU, write the GenAI "changes by me" paragraph, and update the Gantt paragraph if the chart changed.

## 27 November 2026

### New session scored against my reviewed labels

- Finished reviewing all 26 photos of the 26 November session in the label editor: 22 pads, with photos 22 and 23 marked as station hardware rather than pads. Stored as `data/field_tests/2026-11-26_cv_reviewed`.
- Scored all four versions with the same protocol as the earlier test sets (box match IoU ≥ 0.5, full-image instance IoU). At confidence 0.75 the precision / recall / contact IoU were:
  - synthetic baseline: 0.77 / 0.77 / 0.67;
  - reviewed-v2: 0.94 / 0.77 / 0.66;
  - v3: 1.00 / 0.91 / 0.82;
  - v4: 1.00 / 0.95 / 0.88, with no box on any of the six non-pad photos.
- Every missed pad was translucent Flexible 50A, B01 by all four. With the labelled boxes given, all versions segment the contact face of PLA, grey resin and Flexible 80A at IoU 0.89 or more. On Flexible 50A they differ sharply: 0.15, 0.01, 0.77 and 0.90. So the station photos mainly taught v4 the translucent pads.
- Scored on the original phone photos, not the label editor's copies: the copies are re-saved JPEGs, which lowered one borderline detection from 0.79 to 0.74. The evaluator now applies the phone's rotation tag; none of the earlier datasets has one, so earlier results are unchanged.
- The labels started from v4's outlines, and my final labels agree with those drafts at contact IoU 0.88, about v4's own score. v4's IoU may therefore be favoured, which the report states. Precision and recall are not affected.
- Updated Table 2 and the results paragraph of the preliminary report. The previous version is kept in `previous/`.

### Supervisor meeting and report revision — 27 November 2026

- Asked Edd whether the methods and results should cover the laser. His view: there is already plenty to report, so those sections should show what has been done; the laser belongs in the plan.
- Edd asked why there are four image sets, and why they were not all taken on the conveyor or all on random backgrounds. The reasons:
  - The conveyor station was not assembled when the first real photographs were taken.
  - The varied benches and fabrics were deliberate, so that the model learns the pad rather than one setting and stays useful beyond this station.
  - Once the station worked, photographs on the belt adapted the model to the scene it actually inspects.
- Revised the preliminary report accordingly:
  - **Methods:**
    - The image sets are explained as stages, each with its reason.
    - New paragraph on controlling error: every stage adds error, which later stages inherit. The station measures its error rather than assuming it away (belt direction measured and the mapping aligned to it, camera above the stop line, a second photograph before the final correction, a signed stop error on every run).
    - The planned laser and load-capacity work is shortened to one paragraph with its equation.
  - **Results:**
    - The B01 stop error is traced to detection, not motion, as an example of error passing through the pipeline.
    - A paragraph on why a camera limits scratch detection: PatchCore judges appearance, a scratch shows only in the right light, and a hairline scratch shrinks to about one pixel at the scoring resolution. Depth needs the laser.
  - **Conclusions:** lessons updated to match.
- Word counts: methods 489 of 500; results 244 of 250; results and conclusions with captions 438 of 450. Word's own count, which also counts symbols such as × and ±, gives methods 493 and results with conclusions 442.
- Correction to the 26 November figure above: the results section was then 196 words of text. Captions count only toward the 450-word total for results and conclusions. Previous version kept as `previous/FYP-preliminary-report-before-edd-27nov`.


## 1 December 2026

- Every approach was refused with "Move exceeds the configured travel or speed limit": at the new belt scale (147.16 pulses/mm) the 10.75 mm/s limit is 1581.97 pulses/s, and rounding the rate to the nearest whole pulse gave 10.7502 mm/s. Moves at the limit now use the fastest whole rate within it; the travel limit follows the gap measured in the first photo.
- Positioning now follows the method in the report (look-then-move): photo 1 finds the pad, the belt brings its leading edge under the lens, photo 2 there measures the gap, and one gentle final move covers it. The iterative corrections near the stop line were dropped, because a photo further from the lens carries more parallax and distortion than the one it would correct; a photo after the final move is kept as a check only, so every run still has a measured stop error. The iterative mode remains selectable for comparison.
- Positioning speed set to the report's 10 mm/s (it had been 80 % of the firmware pulse limit, 10.75 mm/s at the new scale), with the gentle 4 mm/s² ramps on both the centring and the final move, as in Figure 4.
- First 12 look-then-move runs, ruler-checked: pads stopped 4.60 ± 0.88 mm before the line instead of 2 mm. The final move had been shortened by the travel ratio learnt on the centring move (2.15 mm on average, r = 0.82 with the ruler gap); that ratio compares the edge-of-image photo 1 with photo 2, so it measured the camera's edge error, not the belt. The final move now covers exactly the gap measured in photo 2; the remaining offset was +0.45 ± 0.52 mm. The check photo disagreed with the ruler by 3.2 mm, so the ruler is the stop-error reference (`results/station_positioning_2026-12-01/`).
