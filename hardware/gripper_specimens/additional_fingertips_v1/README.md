# Additional mechanical gripper fingertips — 23 November 2026

Open `PRINT_5_ADDITIONAL_GRIPPER_FINGERTIPS.stl` at **100% scale, millimetres**. All five study specimens are arranged in one STL as separate pieces, with their lowest points on Z=0. Overall envelope: **186.361 × 87.364 × 18.000 mm**. Keep the supplied orientation; centre the group on the plate. No fusion, decimation, scaling, mounting redesign or change to any contact surface was performed. Only rigid positioning was applied. These are sourced research/community examples of established mechanical contact geometries; no market-frequency claim is made for these exact models.

## Extract the print models

The 83 MB STL is stored losslessly as 13 ordered archive parts in [archive/](archive/) to avoid duplicating large meshes in Git. Run `python3 install_models.py` in this directory. It verifies SHA-256 and writes the complete five-piece STL plus a separate textured-pair-only STL. The ZIP uses LZMA compression: Python extraction is the recommended route. No external packages are required. Import the resulting STLs at 100% scale in millimetres.

## Contents and identification

| Pieces | Source | Dimensions per piece, approximately | Purpose |
| --- | --- | --- | --- |
| Two textured tips, lower row | GS_Rough, Emma L. D. Lieker | 39.09 × 24.45 × 11.27 mm | Dense normal texture, raised nubs and serrated edge |
| Two triangular precision tips, upper row | GS_Pincher, Emma L. D. Lieker | 41.35 × 27.06 × 9.53 mm | Narrow pinch-contact geometry |
| One large finger, right | MAGPIE Finger V4 covered, Correll Robotics Lab | 71.36 × 87.36 × 18.00 mm | Larger integrated finger geometry from another research gripper |

Exact bounds and mesh checks are in `mesh_audit.json`. Refer to `PRINT_LAYOUT.png` to identify the pieces. Filename and count refer to five study specimens, not five gripper mechanisms. Sleeves, actuators, couplers and other mounting hardware are NOT included. This set is for stand-alone inspection research, not a complete functioning gripper assembly or a claim of compatibility with your ten existing printed designs. MAGPIE originally uses grip tape; a bare printed contact surface is a different surface condition.

## Suggested first print (PLA, 0.4 mm nozzle)

- Layer height: **0.15 mm**; use 0.20 mm if prioritising speed. Keep the actual settings in your specimen log.
- Walls: **3–4**. Infill: **40% gyroid**. Top/bottom thickness: **1.0–1.2 mm**.
- Use the matching material/printer profile for temperature, cooling and adhesion.
- Start with a **5 mm brim**, especially for the textured tips' limited first-layer contact.
- Enable supports where the slicer finds unsupported mounting/back overhangs. Check layer preview; retain clean inspection faces and avoid support contact on the textured face where feasible. These files have NOT been physically printed or sliced in this session, so support-free printing is not claimed.
- Outer-wall speed around **25–30 mm/s** is a reasonable starting point for preserving small texture features. Confirm that the slicer actually resolves them with the selected line width; do not assume the fine CAD features will all print with a 0.4 mm nozzle.
- The unscaled footprint plus a 5 mm brim is about 196.4 × 97.4 mm; check your printer's enabled build area and extruder clearance.

Source author's settings for GS_Rough/GS_Pincher: PETG recommended, PLA acceptable, 0.20 mm layers, 40–60% infill, at least three walls; supports may be needed. MAGPIE recommends PLA, 30% gyroid or solid. The settings above are proposed study-print settings, not an executed slicer profile.

## Research use

Print intact baselines first. These new textures/geometries are not automatically covered by the existing detector, contact segmenter or PatchCore normal bank. Check localisation and collect normal examples before interpreting CHECK labels as damage. Keep physical specimen identities across views and damage states. Changing material changes surface appearance and mechanical response; an all-PLA print does not reproduce rubber compliance. The dense textured CAD is intentionally preserved and makes the combined STL roughly 83 MB.

## Sources and permissions

1. **GripperSleeve Collection**, Emma L. D. Lieker:
   - https://github.com/emmalieker/Robotiq-2F85-CustomGripperSleeve
   - `GS_Rough/GS_Rough.stl`, Git blob `62be692f72fbf63d290536c2d03479dadbbd0fcf`.
   - `GS_Pincher/GS_Pincher.stl`, Git blob `188c08b5d4bd40ce83d322d2ab74ba12d166b5fd`.
   - **CC BY-NC-ND 4.0**: https://creativecommons.org/licenses/by-nc-nd/4.0/
   - The collection retains the source geometries, with only rigid placement. No modified contact designs are distributed. Preserve this attribution and the included licence. Noncommercial study use only; do not distribute modified versions of these designs under this package's attribution.
2. **MAGPIE**, Correll Robotics Lab, University of Colorado Boulder:
   - https://github.com/correlllab/magpie_assembly
   - `CAD/Finger V4 - covered.stl`, Git blob `e86354217f99ef4cf1a37451095dafe4770bb000`.
   - MIT licence; full notice included in `MAGPIE_MIT.txt`.

The original smaller pinch/MAGPIE source meshes are in `sources/`; the original textured pair is available from its credited upstream URL. All five positioned pieces are preserved in the compressed print archive. SHA-256 and Git blob checks verify provenance. `install_models.py` extracts and verifies the five-piece STL and also writes a separate textured-pair-only print STL using the same triangles. Edge-incidence checks found no boundary or non-manifold edges and no zero-area faces, but do not establish absence of all possible self-intersections. Each original textured tip also contains four microscopic disconnected closed shells (below 0.07 mm bounding size), preserved unchanged; these are below ordinary 0.4 mm FDM resolution. There are five main study pieces. Physical printing and slicer validation remain to be performed.
