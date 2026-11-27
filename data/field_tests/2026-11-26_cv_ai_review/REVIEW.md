# Individual image label review — 26 November 2026

All 26 original photographs were visually inspected individually, using enlarged original/overlay comparisons and full-scene checks. This is an AI-assisted annotation pass, not independent human ground truth or a claim of pixel-perfect boundaries.

Mask corrections were saved for 13 images; accurate drafts were retained on the others. Added missed target instances in photos 18, 22 and 23. Photos 19 and 20 retain separate pad instances. Photo 7 exposes the mounting/back face and has no visible contact label. The empty scene (21) and designated non-pad scenes (24–26) remain negatives.

Photos 22 and 23 are flagged in the editor: their body masks were drawn, but the visible contact region cannot be established reliably. Their empty contact masks mean UNKNOWN, not confirmed absence; exclude these contact labels from segmentation evaluation/training until resolved. Photo 23 is heavily overexposed. Clear resin also limits fine surface/side-wall boundary certainty.

All other images retain the editor state `unreviewed` deliberately: its approval ticks are exported as independent human verification. Each image note identifies the AI review. Review completion and correction details are recorded here and in `individual_review.json`; no human verification is claimed.

Saved through the live editor API with revision checks. All 26 saved masks were read back and checked for image dimensions, known instance IDs, nonempty labelled bodies and contact containment. Original photographs, input masks, annotations and split assignments were unchanged. The pre-edit states are preserved in `before_ai_review.zip`. Models were not retrained and previous evaluation metrics were not replaced.

| Photo | Image | Body pixels changed | Contact pixels changed | Review |
| --- | --- | ---: | ---: | --- |
| 1 | photo_01_P02 | 0 | 0 | AI inspected |
| 2 | photo_02_P04 | 0 | 0 | AI inspected |
| 3 | photo_03_P08 | 0 | 0 | AI inspected |
| 4 | photo_04_G03 | 0 | 8114 | AI inspected |
| 5 | photo_05_G05 | 2650 | 0 | AI inspected |
| 6 | photo_06_G07 | 0 | 1203 | AI inspected |
| 7 | photo_07_G09 | 4304 | 9699 | AI inspected |
| 8 | photo_08_A01 | 0 | 0 | AI inspected |
| 9 | photo_09_A02 | 0 | 0 | AI inspected |
| 10 | photo_10_A03 | 0 | 0 | AI inspected |
| 11 | photo_11_A04 | 0 | 0 | AI inspected |
| 12 | photo_12_A07 | 0 | 0 | AI inspected |
| 13 | photo_13_B02 | 4362 | 6845 | AI inspected |
| 14 | photo_14_B04 | 2231 | 4697 | AI inspected |
| 15 | photo_15_B06 | 2673 | 4344 | AI inspected |
| 16 | photo_16_B08 | 1259 | 2533 | AI inspected |
| 17 | photo_17_B10 | 4964 | 12185 | AI inspected |
| 18 | photo_18_B01 | 131009 | 125227 | AI inspected |
| 19 | photo_19_P01-G02 | 0 | 0 | AI inspected |
| 20 | photo_20_A05-B03 | 0 | 21083 | AI inspected |
| 21 | photo_21_nonpad | 0 | 0 | AI inspected |
| 22 | photo_22_unknown | 45977 | 0 | Contact boundary uncertain |
| 23 | photo_23_unknown | 51057 | 0 | Contact boundary uncertain |
| 24 | photo_24_nonpad | 0 | 0 | AI inspected |
| 25 | photo_25_nonpad | 0 | 0 | AI inspected |
| 26 | photo_26_nonpad | 0 | 0 | AI inspected |

## Individual notes

- **01:** Checked full scene, body and contact boundaries; retained accurate draft. Rounded left/bottom side wall remains outside the contact face.
- **02:** Checked rotated pad and mounting holes; retained accurate body and main face. Mounting end excluded from contact.
- **03:** Checked body and complete grooved contact face; retained draft. Print texture/groove is not a mask hole.
- **04:** Replaced fragmented contact mask: the complete visible grooved face is contact, including its channel; removed spurious internal holes. Side wall excluded.
- **05:** Retraced body to remove belt/shadow spill along the left and lower edges. Retained the visibly correct contact-face boundary.
- **06:** Retraced the broad top contact face, excluding the drilled mounting end and the narrow left side wall.
- **07:** Mounting/back face is exposed. Removed false contact patches; no visible gripping face labelled. Retraced flange/body including the notch, excluding the belt.
- **08:** Checked damaged A01: retained the entire face and outline. Scratches are part of the surface, not holes.
- **09:** Checked damaged A02: retained surface including scratches; mounting flange excluded.
- **10:** Checked damaged A03: retained surface including scratches and nonstraight top edge; mounting flange excluded.
- **11:** Checked A04: retained top face and mounting flange separation; no unobserved defect labels added.
- **12:** Checked A07: retained surface and body; visible side wall/mounting tab excluded from contact.
- **13:** Replaced contact fragmentation across the transparent plate. Transmitted mounting features are not holes in its front face. Retraced the visible body and small end protrusion; transparency limits exact subpixel face/side separation.
- **14:** Retraced transparent pad and mounting-end protrusions. Replaced fragmented contact region with the continuous visible main face; excluded projecting end burrs. Internal/transmitted support features and highlights are not contact-mask holes.
- **15:** Retraced transparent grooved face as one continuous contact region, including the specular highlight and groove; removed spurious holes. Mounting-end protrusions remain body only.
- **16:** Filled spurious contact holes in the clear curved face; body retraced around visible mounting/burr outline. Underlying bubbles/supports visible through the resin are not open holes. Transparent face boundary has limited optical certainty.
- **17:** Separated broad distal contact face from proximal mounting arm/back features; replaced disconnected false patches. Body retraced around actual flange and end protrusions.
- **18:** Added missed B01 transparent pad and its continuous visible face. Bright/transmitted mounting features are retained within the face rather than treated as belt or holes; clear material limits precise side-wall separation.
- **19:** Checked both separate pads and complete scene; retained two accurate instance masks, contact faces and separation.
- **20:** Retained separate A05/B03 instances. Replaced the fragmented transparent B03 contact region with its complete grooved main face, preserving the groove and reflection as surface pixels.
- **21:** Checked complete image: empty belt, no target pad.
- **22:** Added missing triangular pinch-type gripper fingertip, consistent with project GS_Pincher geometry; preserved the open triangular hole. Contact face cannot be established accurately from this view: left unlabelled and flagged, NOT asserted absent. No new specimen ID assigned.
- **23:** Added missing textured mechanical fingertip, consistent with project GS_Rough silhouette. Saturated white pixels conceal face/side and texture boundaries; contact left unlabelled and flagged, NOT asserted absent. No speculative damage or specimen identity added.
- **24:** Checked complete image: designated non-pad bracket, kept as negative example.
- **25:** Checked complete image: designated non-pad mounting part, kept as negative example.
- **26:** Checked complete image: designated non-pad angled bracket, kept as negative example.
