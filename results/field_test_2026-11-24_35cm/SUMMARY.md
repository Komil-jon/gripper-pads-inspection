# Field test 24 November 2026 — phone at 35 cm

**Label status: DRAFT — PROVISIONAL.** Reference-matched numbers (TP/FP/FN, precision/recall, IoU, "on pad") use assistant draft boxes/outlines that the owner has not yet reviewed. Do not quote them as final results. Count-based columns do not depend on labels.

## Setup

- 50 photos from one session: 39 pad photos of 36 physical specimens (3 repeat views of PLA P01–P03) and 11 negatives (station parts/non-target objects, no pad).
- Damaged (scratched by the owner): FLEX80-P01-A, FLEX80-P02-A, FLEX80-P03-A. All others intact.
- Capture-plan notes: Owner-confirmed on 24 November 2026 after the photo order was checked: PLA P01-P09 first, then one repeat each of PLA P01-P03 at the end. Photos 41-50 are station parts/non-target objects with no pads. Damage: Flexible 80A v2 P01-P03 were scratched by the owner before capture. Photo 19 is not a target pad (owner confirmed after comparison with the P10 design reference and the P10 training photos); it is treated as a non-target photo.
- Phone fixed above the conveyor at 35 cm (scanCONTROL 2700-100 working distance); batch 1 was about 43 cm. Native 3000 × 4000 JPEGs, phone torch on.
- Original ZIP SHA-256 `1ac5f77b14d6908b08a2f1b6e55601624410513ff6798ab993f1d9ae3e5af492`; per-image hashes in `data/field_tests/2026-11-24_35cm_manifest.csv`. Specimen identity applied by capture order (contiguous trial index, strictly increasing timestamps), confirmed by the owner.
- Models (active `weights/v3`, run `v3_20261103_215402_853144`): detector `f4f8fe6d8918ff8aad05714940ac0fc2872e366a4bf3b6f431ccbb6d307e007f`, U-Net `7c2f70bf7f03fd48f02ed770cccf107fa22f381f2ecc3a5107ddffef72f55290`, PatchCore `47a530dd4bf89e908bdb9b6fb8029ba28b196f30d7e2a59cf6499cdff772f5ed`.
- Detector confidence 0.75 (frozen batch-1 operating point), segmentation threshold 0.5, stored PatchCore threshold 2.8677 (unchanged). Inputs 768, 1024, 1280 px on the same photos; device mps.

## Report table — detection by material

Detected / missed are pad photos; FP = extra boxes. Matched at box IoU ≥ 0.5 to DRAFT boxes (provisional).

| Material | Photos (specimens) | 768: det / miss / FP | 1024: det / miss / FP | 1280: det / miss / FP |
| --- | --- | --- | --- | --- |
| PLA | 12 (9) | 12 / 0 / 1 | 12 / 0 / 4 | 12 / 0 / 3 |
| Grey resin | 9 (9) | 9 / 0 / 0 | 9 / 0 / 0 | 9 / 0 / 1 |
| Flexible 80A v2 | 8 (8) | 8 / 0 / 0 | 8 / 0 / 1 | 8 / 0 / 3 |
| Flexible 50A | 10 (10) | 9 / 1 / 0 | 9 / 1 / 0 | 10 / 0 / 0 |
| **ALL TARGET PHOTOS** | 39 (36) | 38 / 1 / 1 | 38 / 1 / 5 | 39 / 0 / 7 |
| **NEGATIVES (no pad)** | 11 (0) | — / — / 1 (1 photos) | — / — / 2 (2 photos) | — / — / 1 (1 photos) |

| Input | TP | FP | FN | Precision | Recall | F1 | Body IoU (n) | Contact IoU (n) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 768 | 38 | 2 | 1 | 0.950 | 0.974 | 0.962 | 0.926 (39) | 0.749 (39) |
| 1024 | 38 | 7 | 1 | 0.844 | 0.974 | 0.905 | 0.869 (39) | 0.713 (39) |
| 1280 | 39 | 8 | 0 | 0.830 | 1.000 | 0.907 | 0.878 (39) | 0.718 (39) |

Precision/recall count every box on all 50 photos (negatives included). IoU is full-image union IoU per pad photo (extra predicted regions and missed labelled regions included), averaged over labelled pad photos. Draft contact outlines are only the body outline shrunk inwards, so the draft contact IoU is not meaningful until contact faces are redrawn.

### Where the false positives are

| Input | Photo | Specimen / negative | Confidence | Box x1, y1, x2, y2 (px) |
| --- | --- | --- | --- | --- |
| 768 | 3 | PLA-P03-A | 0.757 | 58, 2300, 186, 2555 |
| 768 | 49 | negative | 0.761 | 442, 3003, 647, 3426 |
| 1024 | 3 | PLA-P03-A | 0.7806 | 583, 3447, 800, 4000 |
| 1024 | 5 | PLA-P05-A | 0.7754 | 507, 3414, 719, 3999 |
| 1024 | 6 | PLA-P06-A | 0.7694 | 506, 3392, 722, 4000 |
| 1024 | 9 | PLA-P09-A | 0.7986 | 507, 3394, 723, 4000 |
| 1024 | 24 | FLEX80-P05-A | 0.7881 | 469, 2985, 671, 3416 |
| 1024 | 42 | negative | 0.8532 | 382, 3396, 596, 4000 |
| 1024 | 47 | negative | 0.7506 | 449, 3461, 664, 4000 |
| 1280 | 1 | PLA-P01-A | 0.7569 | 577, 2993, 781, 3410 |
| 1280 | 2 | PLA-P02-A | 0.8672 | 573, 3005, 775, 3410 |
| 1280 | 3 | PLA-P03-A | 0.8827 | 580, 2994, 783, 3419 |
| 1280 | 16 | RESIN-P07-A | 0.7786 | 514, 3425, 733, 4000 |
| 1280 | 20 | FLEX80-P01-A | 0.8742 | 465, 2998, 678, 3410 |
| 1280 | 23 | FLEX80-P04-A | 0.8726 | 469, 3004, 677, 3412 |
| 1280 | 24 | FLEX80-P05-A | 0.8741 | 469, 3000, 685, 3414 |
| 1280 | 46 | negative | 0.8073 | 449, 3013, 651, 3436 |

Check the overlays: in this run every unmatched box lay on fixed station hardware at the lower-left belt frame or the left frame edge, not on the negative objects themselves. A fixed belt region of interest is a candidate fix; it was identified after seeing these results, so it must be frozen and tested on new photos before it can be reported as an improvement.

## PatchCore surface scores

Stored threshold 2.8677 (unchanged). A score is "trusted" only if the surface is on a pad (reference-matched box) and its contact mask is not undersized (contact < 0.3 × body, < 16 scored cells, or body < 0.5 × reference body; rule fixed before looking at scores).

| Input | Pad surfaces scored | Undersized (excluded) | Intact flagged / trusted | Damaged flagged / trusted | Intact score range | Exploratory AUROC (all materials) |
| --- | --- | --- | --- | --- | --- | --- |
| 768 | 38 | 1 | 3 / 34 | 2 / 3 | 2.108–3.198 | 0.88 |
| 1024 | 38 | 1 | 3 / 34 | 2 / 3 | 2.131–3.188 | 0.88 |
| 1280 | 39 | 1 | 3 / 35 | 2 / 3 | 2.131–3.196 | 0.86 |

### Damaged Flexible 80A v2 pads vs intact pads

| Input | Specimen | Condition | Score | Flagged | Contact/body | Note |
| --- | --- | --- | --- | --- | --- | --- |
| 768 | FLEX80-P01-A | damaged | 2.891 | yes | 0.988 |  |
| 768 | FLEX80-P02-A | damaged | 2.958 | yes | 0.902 |  |
| 768 | FLEX80-P03-A | damaged | 2.694 | no | 0.931 |  |
| 768 | FLEX80-P04-A | intact | 2.322 | no | 0.937 |  |
| 768 | FLEX80-P05-A | intact | 2.320 | no | 0.941 |  |
| 768 | FLEX80-P06-A | intact | 2.364 | no | 0.979 |  |
| 768 | FLEX80-P07-A | intact | 2.692 | no | 0.898 |  |
| 768 | FLEX80-P08-A | intact | 2.802 | no | 0.991 |  |
| 1024 | FLEX80-P01-A | damaged | 2.941 | yes | 0.988 |  |
| 1024 | FLEX80-P02-A | damaged | 2.957 | yes | 0.899 |  |
| 1024 | FLEX80-P03-A | damaged | 2.687 | no | 0.929 |  |
| 1024 | FLEX80-P04-A | intact | 2.347 | no | 0.936 |  |
| 1024 | FLEX80-P05-A | intact | 2.287 | no | 0.937 |  |
| 1024 | FLEX80-P06-A | intact | 2.364 | no | 0.98 |  |
| 1024 | FLEX80-P07-A | intact | 2.559 | no | 0.897 |  |
| 1024 | FLEX80-P08-A | intact | 2.866 | no | 0.99 |  |
| 1280 | FLEX80-P01-A | damaged | 2.944 | yes | 0.987 |  |
| 1280 | FLEX80-P02-A | damaged | 2.957 | yes | 0.896 |  |
| 1280 | FLEX80-P03-A | damaged | 2.691 | no | 0.929 |  |
| 1280 | FLEX80-P04-A | intact | 2.346 | no | 0.936 |  |
| 1280 | FLEX80-P05-A | intact | 2.385 | no | 0.942 |  |
| 1280 | FLEX80-P06-A | intact | 2.334 | no | 0.98 |  |
| 1280 | FLEX80-P07-A | intact | 2.690 | no | 0.896 |  |
| 1280 | FLEX80-P08-A | intact | 2.791 | no | 0.991 |  |

| Input | Material (intact, trusted) | n | Min | Median | Max | Flagged |
| --- | --- | --- | --- | --- | --- | --- |
| 768 | PLA | 12 | 2.108 | 2.370 | 2.676 | 0 |
| 768 | Grey resin | 9 | 2.376 | 2.512 | 2.593 | 0 |
| 768 | Flexible 80A v2 | 5 | 2.320 | 2.364 | 2.802 | 0 |
| 768 | Flexible 50A | 8 | 2.645 | 2.755 | 3.198 | 3 |
| 1024 | PLA | 12 | 2.131 | 2.393 | 2.622 | 0 |
| 1024 | Grey resin | 9 | 2.371 | 2.522 | 2.580 | 0 |
| 1024 | Flexible 80A v2 | 5 | 2.287 | 2.364 | 2.866 | 0 |
| 1024 | Flexible 50A | 8 | 2.651 | 2.783 | 3.188 | 3 |
| 1280 | PLA | 12 | 2.131 | 2.375 | 2.620 | 0 |
| 1280 | Grey resin | 9 | 2.384 | 2.521 | 2.586 | 0 |
| 1280 | Flexible 80A v2 | 5 | 2.334 | 2.385 | 2.791 | 0 |
| 1280 | Flexible 50A | 9 | 2.671 | 2.819 | 3.196 | 3 |

Material-matched exploratory AUROC (3 damaged vs 5 intact Flexible 80A v2): 768: 0.93, 1024: 0.93, 1280: 0.93.
Undersized contact masks (score not trusted): 768 trial 28 FLEX-P01-A (contact/body 0.25 < 0.3, score 2.672); 1024 trial 28 FLEX-P01-A (contact/body 0.29 < 0.3, score 2.654); 1280 trial 28 FLEX-P01-A (contact/body 0.03 < 0.3; scored cells 12 < 16, score 2.825).

Interpretation: three damaged specimens make every damage number a pilot/calibration observation. Any threshold chosen from these scores is development data and needs a separate damaged/intact test set. PatchCore scores unusual appearance, not scratch depth or grip capacity.

## Inference time per photo

Interleaved run: all three input sizes loaded together, size order shuffled per photo, 3 repeats per photo, median per photo; photo already decoded in memory; device synchronised; warm-up excluded.

| Input | All 50 photos: median / mean / p90 (ms) | Photos with one pad: median / p90 (ms) |
| --- | --- | --- |
| 768 | 117.5 / 116.3 / 168.3 | 120.9 / 168.4 (n=38) |
| 1024 | 123.7 / 133.1 / 212.3 | 125.5 / 174.3 (n=35) |
| 1280 | 131.3 / 142.1 / 215.6 | 131.4 / 191.0 (n=33) |

The first sequential analysis run (one size after another) also recorded times (`tables/timing.csv`); its order effects made 1280 look faster than 768, so it is not used for comparison.

## Comparison with batch 1 (about 43 cm)

Same 36 target specimens in the same order (batch 1 had 37 photos; its photo 19 is the same out-of-catalogue part, so it is excluded here as well). Batch 1 saved phone results at input 768, confidence 0.75: 22/36 of these specimens had a detection (reproduced from the batch-1 ZIP). Batch 1 also reported 34/37 draft-reference matches at input 1280 (detector-only diagnostic, unreviewed labels, including that part).

| Input | Batch 1 (43 cm) specimens detected | This batch (35 cm), first views detected |
| --- | --- | --- |
| 768 | 22 | 35 / 36 |
| 1024 | not run | 35 / 36 |
| 1280 | 34/37 draft matches (incl. photo-19 part) | 36 / 36 |

Camera height, scene framing, session and the condition of three specimens all changed between batches, so the improvement cannot be attributed to camera height alone. The controlled comparison is between input sizes on the same new photos.

## Exploratory confidence sweep (detector only)

Candidates generated once at confidence 0.25 per input size and filtered. Exploratory: choosing an operating point from this batch would make it development data.

| Confidence | 768: target photos with box / negative boxes / TP-FP-FN | 1024: target photos with box / negative boxes / TP-FP-FN | 1280: target photos with box / negative boxes / TP-FP-FN |
| --- | --- | --- | --- |
| 0.25 | 39 / 32 / 39-144-0 | 39 / 36 / 39-169-0 | 39 / 43 / 39-215-0 |
| 0.3 | 39 / 26 / 39-121-0 | 39 / 32 / 39-138-0 | 39 / 34 / 39-175-0 |
| 0.35 | 39 / 23 / 39-104-0 | 39 / 30 / 39-116-0 | 39 / 30 / 39-136-0 |
| 0.4 | 39 / 21 / 39-89-0 | 39 / 28 / 39-99-0 | 39 / 19 / 39-99-0 |
| 0.45 | 39 / 12 / 39-62-0 | 39 / 23 / 39-80-0 | 39 / 13 / 39-77-0 |
| 0.5 | 39 / 9 / 39-44-0 | 39 / 18 / 39-60-0 | 39 / 7 / 39-56-0 |
| 0.55 | 39 / 5 / 39-37-0 | 39 / 17 / 39-52-0 | 39 / 5 / 39-41-0 |
| 0.6 | 39 / 3 / 39-31-0 | 38 / 13 / 38-44-1 | 39 / 5 / 39-31-0 |
| 0.65 | 39 / 3 / 39-22-0 | 38 / 10 / 38-34-1 | 39 / 4 / 39-22-0 |
| 0.7 | 39 / 2 / 39-9-0 | 38 / 7 / 38-18-1 | 39 / 4 / 39-16-0 |
| 0.75 | 38 / 1 / 38-2-1 | 38 / 2 / 38-7-1 | 39 / 1 / 39-8-0 |
| 0.8 | 36 / 0 / 36-0-3 | 38 / 1 / 38-1-1 | 39 / 1 / 39-6-0 |
| 0.85 | 34 / 0 / 34-0-5 | 38 / 1 / 38-1-1 | 37 / 0 / 37-5-2 |
| 0.9 | 29 / 0 / 29-0-10 | 38 / 0 / 38-0-1 | 33 / 0 / 33-0-6 |

## Limitations

- One session, one camera position and lighting; 36 physical specimens (39 pad photos); 11 non-target photos.
- Three damaged specimens, all Flexible 80A v2; damage sensitivity is not established.
- Reference labels are unreviewed drafts; reference-based numbers are provisional.
- Specimens and settings overlap with earlier development work; this is not an untouched held-out test.
- Times are model inference on this Mac (MPS); phone capture, transfer and JPEG decoding are excluded.

## Files

- `tables/` per-photo, per-material, PatchCore, sweep, timing and batch-1 comparison CSVs; `results.json`.
- `overlays/size_*/trial_NN.jpg` model overlays; `runs/size_*/inspections/` full inspection JSON with exact masks.
- `labels/reference_reviews_DRAFT.json` draft labels for Studio; `labels/draft_preview.jpg`.
