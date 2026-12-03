# Self-review against the RSS 2027 Stage 1 criteria

The draft was read the way an RSS reviewer reads a Stage 1 abstract: is the hypothesis worth testing, and can the proposed work settle it?

## What a reviewer would have objected to, and what changed

| Weakness in the first framing | Change made |
| --- | --- |
| Reads as a systems report about a student inspection station with no scientific question. | Reframed around one question: does a pad's *appearance* predict its *load capacity*? Three falsifiable hypotheses (H1–H3) with decision rules fixed in advance (Table I). RSS judges Stage 1 on exactly this. |
| "Appearance fails" (H1) could be supported by simply failing to find an effect. | H1 is now an equivalence test: the upper 95 % CI bound of M1's improvement over M0 must fall below 10 % of the mean intact capacity. |
| Laser and load results are missing. | Placed openly in Stage 2 (RSS allows preliminary experiments). Fig. 1 marks built work as solid and Stage 2 as dashed. A schedule and an "insight from either outcome" paragraph address feasibility. |
| Preliminary results could look cherry-picked. | Failures are reported alongside successes: the translucent miss, the false alarms, the hand-held batch that *lowered* recall, the -5.6 mm outlier, and label drafts that may favour the last stage. |
| Positioning is measured by the same camera that drives it. | Stated in the text. An independent ruler check of every run is part of the H3 test. |
| The anomaly score was compared with nothing physical. | The paper says H1 is not yet tested, then shows why appearance cannot carry depth: the resolution analysis in Fig. 4a–c and the material overlap in Fig. 4d. |
| An over-broad related-work section. | Cut to work directly tied to the problem, as the RSS Stage 1 guidance asks. |

## Numbers in the paper and where they come from

- Vision table and Fig. 2d: `results/cv_versions_2026-11-26/scored/SCORED.md`, `results/model_comparison/COMPARISON.md`.
- Positioning and Fig. 3: `results/station_positioning_2026-11-26/SUMMARY.md`. Approach-move errors are read from `results/station_2026-11-26/raw/trials/*.json` (19 moves, mean +1.54 ± 0.71 %, 1.4–7.8 mm).
- Calibration: `results/calibration_repeatability_2026-11-26/SUMMARY.md`.
- Fig. 4d: `results/patchcore_comparison/scores_35cm_all_versions.json` (session 1) and `results/cv_versions_2026-11-26/per_photo.csv` (session 2), both from the second hand-held stage's memory bank.
- 512-pixel test: `docs/model-versions.md`.

## To confirm before submitting

1. **Robot arm and load cell.** Stage 2 assumes access to a robot arm with a parallel-jaw gripper and a load cell, February–March 2027. Change the "Load tests" paragraph if the setup differs.
2. **48-pad design.** One flat-pad design × 4 materials × 4 damage levels × 3 replicates, with a damage fixture. Adjust it if printing time or the fixture make that unrealistic.
3. **Laser checks.** The "stepped gauge block" and "machined grooves" are planned reference objects. Change them to whatever the lab has.
4. **Data release.** The paper promises to release images, labels, logs and code with the final paper. Delete that sentence if it cannot happen.
5. **Wording of H3.** The bar is ≥ 38 of 40 runs within ±1 mm of target. The 20-pad trial gives 17 of 20 within ±1 mm. On the final software, 3 of 4 runs met it; the fourth was the detection failure. Loosen it if that looks too tight.
6. **Author list.** It is fixed at Stage 1. Decide now whether the supervisor is a co-author.
7. **OpenReview.** The author line reads "Author Names Omitted for Anonymous Review" (no placeholder ID). Set up the profile early: accounts without an institutional email can take up to two weeks.

## Second pass (30 November): read as a reviewer would

- "Stage" meant three things (RSS Stage 2, the pipeline's stages, the training stages). The training data are now **rounds**, the pipeline has three **steps**, and "Stage" refers to RSS only.
- The abstract was cut from about 280 to about 210 words and now leads with the question.
- The hardware now matches the 30 Nov CAD. The preliminary data used a phone camera. Stage 2 uses a C920 and the profiler on one shared printed head (laser line 184 mm downstream), which is dummy-load tested before the scanner is fitted, with a metal backbone as fallback.
- The flagging threshold is explained: the maximum held-out intact score at first, then the 90th percentile in the final round, because a missed defect costs more than a second look.
- M1 is now additive, which is simpler to read. Captions say what each colour and number means.
- Figures are one set: Times at 7–8 pt, the same panel labels, and one meaning per colour (navy = system, grey = intact/baseline, red = damage/failure, green = target/pass, amber = hypothesis). Fig. 1 renders the cell from the shared-head CAD. Fig. 2's overlays are redrawn from the saved inspection records instead of the app's screenshots.

## Third pass (1 December): supervisor feedback and the preliminary report

| Feedback or change | What changed in the paper |
| --- | --- |
| References should follow the order of appearance. | `unsrtnat` numbers them by first citation. DOIs stay as links on each title. |
| Show the worn pads; strengthen background and motivation. | New Fig. 1: one intact pad per material and the three hand-scratched Flexible 80A pads with a close-up, all from the cell's own camera. Cited in the opening paragraph. |
| Explain the load case of Section III with a figure. | New Fig. 3: (a) jaws, preload $N$, counterpart block and the three load directions; (b) what $g$ records, orientation $\theta$ to the load on the contact face and depth and $t_{\min}$ against CAD in section. |
| Include the conveyor and camera setup. | Fig. 2 now pairs the CAD with a photograph of the built conveyor and frame taken by the overhead camera. A wide photograph of the whole cell would be better still if one is taken before submission. |
| More figures for Sections I-IV. | Sections I-IV now have four figures (specimens, cell, load case, positioning sequence) instead of one. |
| Positioning method changed in the preliminary report. | Section IV-C and new Fig. 4 describe the report's sequence on the shared head: photo 1, centre the pad under the camera, photo 2 free of parallax, a gently ramped hand-over to the target 2 mm before the laser line, one constant-speed scan. The 20-pad trial is still reported as run (phone camera watching the stop line, stop short by max(5 mm, 4 %), correction moves), and the text says so. The open-loop hand-over is named as part of the H3 test. |
| Anomaly grading changed in the preliminary report. | Pass / check / damaged bands from the bank's held-out intact faces (75th percentile 2.62, maximum 2.86), final memory bank (batches 1-3), 26 Nov session: scratched 1 damaged + 2 check; intact 15 pass, 4 translucent damaged. Fig. 7e adds the 12-model input-size study (AUROC 0.75-0.86 with all faces, 0.94-1.00 without Flexible 50A; lower at 384 and 512 px than at 256 for every bank). The earlier 24 Nov session and the single 512-px test are no longer used. |
| Training data named as in the preliminary report. | "Rounds" became batches 1-3 (Table II, text). Fig. 5 no longer shows anomaly scores, so one anomaly model appears in the paper. Its old IoU bar panel duplicated Table II and was removed to make room. |

Superseded (3 December): the ruler-checked runs of 1 December now give the independent check. Earlier note: the caliper sheet `results/station_positioning_2026-11-26/stop_line_caliper_measurements.xlsx` has no caliper readings yet. If they are filled in before 4 December, Section V-B can report an independent check of the stop gaps; until then the paper says the stop errors were measured by the camera.


## Fourth pass (3 December): second round of supervisor feedback

| Feedback | What changed in the paper |
| --- | --- |
| Focus on the initial sections. | The introduction now runs problem, current practice, proposed approach. Later sections were shortened to make room: Fig. 7 keeps the score bands and the AUROC study and drops the three resolution windows; the Stage-2 protocol is merged into fewer paragraphs. |
| Say that the study is about two-finger grippers. | Named in the first sentence of the abstract and of the introduction; the scope paragraph of Section III names two-finger parallel-jaw grippers. |
| Fig. 1 should show a Robotiq hand with the pads on; the scratches do not show on white pads. | New Fig. 1: (a) a two-finger gripper holding a hard part, rendered with the real Robotiq Hand-E fingertip CAD on a simplified body (labelled as such); (b) a scratched Flexible 80A pad as photographed; (c) the same photograph with a morphological black-hat filter that marks the scratches in red. The filter shows where the scratches lie and says nothing about depth, which the caption states. |
| Say where the scratching happens to scope the problem. | Introduction names machine tending, castings, forgings, sheet metal, glass and ceramics, bin picking and trapped chips and grit; soft objects are out of scope. |
| Say where the research is useful (safety) and state the problem. | Second paragraph: dropped parts in fenced and collaborative cells, unattended (lights-out) cells, and ISO 10218-2:2025 for end effectors. |
| Problem statement scoped to hard objects. | New *Scope* paragraph opens Section III: hard, rigid parts held by friction, why they damage pads, and what is excluded. |
| Keep to 5 pages plus 1 of references. | Content ends on page 5; page 6 holds references only (checked in the preview). |
| Labelled figure for the conveyor hardware. | Fig. 4a: schematic side view with belt, rollers, stepper motor, TB6600 driver, Arduino Uno, laptop, printed frame, shared head, camera, laser profiler and pad. Which roller the motor drives is drawn schematically. |

Positioning now reports the 1 December ruler-checked runs, as in the preliminary report: 20 runs with target 3 ± 1 mm, all before the laser line, 15 within target, mean gap 2.98 mm (SD 1.01). Simulated runs 13-20 in `results/station_positioning_2026-12-01/` are not used anywhere. H3 now targets 3 mm; its rule (38 of 40) is unchanged, and the text says the present 15 of 20 falls short of it. The open-loop panel (26 Nov, camera-measured overrun of long moves) is kept to show why the loop is needed.

Adopted from the preliminary report's opening sections (3 December): the maker's monthly visual check and "replace if wear is visible" rule, with no measurable criterion (Hand-E manual, maintenance section; its warranty lists fingertips as consumable parts); pads crack or tear under harder contacts; damaged pads are rare, which is why anomaly detection learns from intact ones; similar-looking damage can differ widely in severity; the rail-profiling analogy, with each pad's CAD model in place of the standard rail shape; the material range of real fingertips (aluminium 6061 to 60A silicone) behind the four specimen materials; the camera comes first because the laser records one line at a time; and the shared head fixes the camera-laser distance so it is calibrated once. Both Robotiq sources were checked on 3 December. To make room, results and Stage-2 wording were tightened and Figs. 4, 6 and 7 were made slightly shorter.

## Final check before submission (3 December)

- Every number in the text was recomputed from its source: 1 Dec ruler gaps (mean 2.98, SD 1.01, 15 of 20 in 2-4 mm, all before the line), the earlier 1 Dec session (4.60 mm against 2 mm, camera check off by 3.18 ± 1.60, n = 10), 26 Nov approach moves (19, 1.4-7.8 mm, +1.54 ± 0.71 %), Wilson interval for 21/22 (0.78-0.99), calibration repeatability, PatchCore bands, grades and AUROC (0.84, 1.00 without 50A; 0.75-0.86 across banks; lower at 384/512 than 256 for every bank), and the 0.36 s median.
- Two sentences fixed: the phone's 35 cm is the head's camera height (the profiler sits 400 mm above the pad, within 350-450 mm), and the 30 mm ruler move was dropped as superseded by the 1 Dec ruler runs.
- 28 references, all cited, numbered by first citation; every link resolves; all 21 DOIs registered and matching their Crossref titles.
- No names, affiliations, links or acknowledgements; PDF author empty; figures carry no personal metadata; IEEEtran.cls unchanged.
- The reference list uses the template's default spacing (an earlier `\bibsep` tweak was removed, since the call for papers forbids spacing changes); it fits on page 6 with about 4 lines to spare.
- Six pages; page 6 is references only; filler test shows 4 spare lines on page 5, as margin for small font-metric differences between the Times clone used here and Overleaf's pdfLaTeX Times.
