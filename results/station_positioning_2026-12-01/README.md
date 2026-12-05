# Look-then-move positioning, 1 December 2026

12 runs (pads named 1-12 in Studio) with the first version of look-then-move: centring move to the image centre, photo 2, one final move of about 177 mm at 10 mm/s with 4 mm/s² ramps. The operator measured the gap between each pad's leading edge and the stop line with a digital caliper (`ruler_vs_camera.csv`, in run order; target 2.0 mm). Raw trial records in `trials/`.

- Caliper gap 4.60 ± 0.88 mm: pads stopped 2.60 mm short of the target on average.
- In this version the final move was shortened by the travel ratio learnt on the centring move (mean 2.15 mm). That ratio compares photo 1, taken at the image edge, with photo 2, so it carried the camera's edge error (+1.3 %) rather than a belt overrun. Caliper gap against shortening: r = 0.82; with the shortening removed the remaining offset is +0.45 ± 0.52 mm.
- Changing the belt scale would not explain it: 148.5 pulses/mm would move pads only 1.18 mm further, and removing the whole shift that way needs 149.7 (ten repeat calibrations gave 148.18 ± 0.32).
- The camera check photo after the final move disagreed with the caliper by 3.18 ± 1.60 mm (n = 10), so the caliper is the stop-error reference; the check photo is not reported as the result.
- Fix (same day): the final move now covers exactly the gap measured in photo 2.

## Second session: final move = gap measured in photo 2, target 3 ± 1 mm

20 runs after the fix, with the target changed to 3 mm before the laser line (tolerance ±1 mm). The operator measured each gap with a digital caliper (`ruler_gaps_3mm_target.csv`, in run order). The trial records for these runs are not in `outputs/studio/trials` on this laptop (the newest there is 16:29).

- Caliper gap 2.98 ± 0.92 mm (mean ± SD); 16 of 20 within 2–4 mm; range 1.3–5.2 mm; all 20 stopped short of the laser line.
