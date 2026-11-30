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
