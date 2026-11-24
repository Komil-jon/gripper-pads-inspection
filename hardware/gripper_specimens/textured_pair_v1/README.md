# Textured gripper fingertip pair — 23 November 2026

**Selected for printing:** `PRINT_TEXTURED_GRIPPER_PAIR.stl`. The 83 MB mesh is not stored twice in Git: run `python3 install_models.py` in [../additional_fingertips_v1/](../additional_fingertips_v1/), which verifies the archive and writes `PRINT_TEXTURED_GRIPPER_PAIR.stl` there (Git blob `f7ad7ad21283c45466960672e844214081dc568d`). Contains only the two GS_Rough textured fingertips shown in the reference image, without the precision tips, MAGPIE finger, sleeves or other mounting hardware.

Import at **100% scale, millimetres**. Keep the supplied orientation and centre the pair on the bed. Envelope: **94.088 × 24.452 × 11.269 mm**. The two main pieces have a nominal 15.912 mm gap. Original geometry and size are preserved; only rigid translations place each piece on Z=0 and space the pair. No decimation, contact-surface editing or remeshing.

## Proposed PLA settings (0.4 mm nozzle)

- Layer height 0.15 mm; 3–4 walls; 40% gyroid infill; top/bottom thickness 1.0–1.2 mm.
- 5 mm brim. Use the exact loaded material's temperature/cooling profile.
- Outer walls about 25–30 mm/s as a starting point.
- Inspect the slicer preview for small nubs and serrations: a 0.4 mm nozzle may omit features below its printable resolution.
- Supports may be needed beneath mounting/back overhangs. Keep supports off the textured inspection face where feasible. This is an oriented STL, not an executed printer job; no physical print or slicer validation has been performed.

## Source and attribution

**GS_Rough — GripperSleeve Collection for Robotiq 2F-85**, by **Emma L. D. Lieker**.

- Source: https://github.com/emmalieker/Robotiq-2F85-CustomGripperSleeve/blob/main/GS_Rough/GS_Rough.stl
- Documentation: https://github.com/emmalieker/Robotiq-2F85-CustomGripperSleeve/blob/main/GS_Rough/README.md
- Original Git blob: `62be692f72fbf63d290536c2d03479dadbbd0fcf`.
- Original SHA-256: `39b254347a3a4a66dc0101654a5600ce8008b98b1507e255ea154d34cde9bb95`.
- Licence: **CC BY-NC-ND 4.0**, https://creativecommons.org/licenses/by-nc-nd/4.0/ — included in [LICENSE.txt](LICENSE.txt).

Noncommercial research collection, with source geometry preserved and only rigid print-layout placement. Retain attribution/licence when sharing; do not distribute modified designs without the necessary permission. These are stand-alone inspection specimens, not a complete mounted gripper. Source compatibility is for the author's sleeve system; compatibility with the owner's printed fingertips is not established.

## Verification and study scope

See [mesh_audit.json](mesh_audit.json) for checksums and dimensions. Both original main tip meshes have no boundary/non-manifold edges or zero-area faces under exact vertex matching. Each source tip includes four microscopic disconnected closed shells, below 0.07 mm bounding dimension; preserved unchanged and below ordinary 0.4 mm FDM resolution. These checks do not exclude every possible self-intersection.

Komiljon chose to print only this textured pair and first test the existing CV pipeline on the physical specimens. Detection of an on-screen 3D view was reported for the textured and precision tips, but not the large MAGPIE finger. This is an informal preliminary observation, not physical-specimen validation. Check pad detection, working-face segmentation and intact-pad PatchCore false alarms separately on the conveyor. Approximately 20–30 real images may provide a pilot. Add reviewed real/synthetic training data and fine-tune only the failing stage if warranted; damaged surfaces never enter PatchCore's normal memory bank. No models have been retrained as part of this CAD update.
