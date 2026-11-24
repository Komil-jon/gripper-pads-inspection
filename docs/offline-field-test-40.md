# Offline repeat test: 40 photos

Gripper Field Test 0.5.1 saves native 3000 × 4000 JPEGs without contacting an inference server in **Offline · planned 40 photos** mode. It installs over the previous standalone Field Test app using the same package and signing key. Existing sessions stay available.

In Field test, start a new offline session, confirm the order/conditions and fixed mount, then check the shown specimen and capture. Tap Next photo to move on. Names, copy A and conditions fill automatically; confirm the physical pad each time. Correct a condition if it changed. No URL, token or prediction is needed. Export this test ZIP after photo 40 using Android's save dialog, then supply the ZIP for offline analysis. Cancelling the camera or failing to save does not advance the plan; successful saves determine progress after restarting the app. Save failures can retry the same original. All saved attempts are retained.

The owner confirmed on 24 November 2026: start at PLA 4 and place the first three PLA specimens twice each at the end.

| Photos | Specimens in order | Planned condition |
| --- | --- | --- |
| 1–6 | PLA P04–P09 | Intact |
| 7–16 | Grey resin P01–P10 | Intact |
| 17–19 | Flexible 80A v2 P01–P03 | Surface damaged |
| 20–24 | Flexible 80A v2 P04–P08 | Intact |
| 25–34 | Flexible 50A P01–P10 | Intact |
| 35–40 | PLA P01, P01, P02, P02, P03, P03 | Intact |

These are 40 views of **37 physical specimens**, including three damaged specimens. Repeat photos keep the same specimen ID with separate repeat indices. The session stores its fixed plan; capture metadata records the planned item and the operator-confirmed actual condition separately. The app asks the operator to confirm all other specimens are still intact rather than inferring condition from appearance. It does not create reference boxes or masks, anomaly scores or successful stage reviews.

Lowering the camera can increase pad pixel size. Record measured height, keep the phone parallel to the belt, check focus and leave a border around the largest pad. Keep camera position and lighting unchanged throughout this batch. Original image resolution remains 12 MP; 768 and 1280 are later detector input sizes, not camera capture settings.

For the next analysis, preserve the old 37-photo baseline and run the same new images through the same checkpoint at both 768 and 1280, initially keeping detector confidence 0.75 and the existing segmentation/anomaly thresholds. Report detection, missed specimens, masks and anomaly scores separately. The earlier diagnostic found 22/37 detections at 768 and 34/37 draft-reference matches at 1280 at confidence 0.75; the 1280 result was detector-only and references remain unapproved. A new camera position and new damage change the experiment, so improvement across batches alone cannot isolate the cause.

Use independent reviewed boxes/masks for IoU and quantitative detection metrics. Treat this damage pilot as calibration/development if selecting a PatchCore threshold from it; validate the chosen threshold on separate specimens later. Three damaged specimens cannot establish broad damage sensitivity, and repeated PLA views do not increase the independent specimen count.
