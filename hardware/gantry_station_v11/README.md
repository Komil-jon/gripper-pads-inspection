# Gantry station V11 — taller risers and camera/laser layout

**Lower-stand arrangement superseded by [V12](../gantry_station_v12/) on 17 November 2026.** V12 uses one 290 mm lower part per original column, omits the old plinth and both V11 riser segments, matches the original 94 × 92 mm foot, and moves the existing rods to 60 mm spacing. The V11 top accessories remain references.

**Status (16 November 2026): engineering prototype, NOT validated for scanner support.**

V11 retains the established [V7 parts](../gantry_station_v7/) and introduces new tall side-riser modules plus camera/scanner positioning interfaces. The camera sits above the conveyor's transverse centreline; the scanCONTROL 2700-100 is offset toward the right support. The existing approximately 232 mm printed columns, 50 mm bottom plinths, two 260 mm connecting bars and V7 bridge must **not** be reprinted solely because of this update.

## Hardware and geometry

- Conveyor belt top: approximately 80 mm above the worktop; conveyor width: approximately 165 mm.
- V7 mounting-hole elevation: approximately 255 mm above worktop.
- New side risers: two 120 mm modules per side, adding 240 mm; intended mounting-hole elevation approximately 495 mm above worktop.
- ScanCONTROL 2700-100: mass approximately 850 g; standard laser measurement standoff 350–450 mm; typical sample top approximately 95 mm above worktop. Optical reference alignment is **not equivalent to the mounting-hole elevation**.
- New riser seam dowel: D7.7 × 18 mm with through-fastening by metal threaded rods. Printed dowels align parts; they must not carry the scanner load.
- Camera adapter: provisional generic 1/4-20/M4 fixture, to be adapted to the physical lab camera.
- Scanner face-C adapter: a *fit-check and metal fabrication concept*, not a load-bearing 3D-printed scanner holder. Confirm the exact mounting-hole positions, screw engagement and optical field on the actual unit.

**Safety:** The scanner needs a properly engineered, bench-anchored metal load path, adequate stiffness and mechanical clearance. Never place the 850 g instrument directly on the tall plastic risers or the print-only adapter. Use a rigid dummy load first and have lab personnel approve the mount.

## CAD model package

The original V11 export is named `FYP_GANTRY_V11_CAMERA_CENTER_LASER_SIDE_TALL_RISERS.zip`; its complete-archive SHA-256 is:

```
05934c77a7257417df5664fb666406c42213e2fdd58768921d1c38093ede567e
```

**The full original V11 CAD archive is now committed in this directory**, verified byte-for-byte against SHA-256 and Git blob hashes. It contains the printable STL models, editable STEP files, S3/UltiMaker 3 print layouts, drawings, and mounting templates. Run the installer below to extract only the new V11 files into the working tree without duplicating unchanged V7 components.

Run from the repository root using the ZIP already in GitHub:

```bash
python3 hardware/gantry_station_v11/install_assets.py hardware/gantry_station_v11/FYP_GANTRY_V11_CAMERA_CENTER_LASER_SIDE_TALL_RISERS.zip
git status --short
git add hardware/gantry_station_v11
git commit -m "Add V11 riser and camera-laser CAD assets"
git push origin main
```

The import script verifies the archive hash, skips unchanged V7 references and writes SHA-256 hashes for imported assets. It does not validate fit, load capacity or Cura slicing. The archive is the canonical source; only extract individual STL/STEP files locally as needed, avoiding redundant expanded copies in GitHub.

## Required physical checks

1. Check current plinth mating holes and existing stand interfaces against actual printed pieces.
2. Dry-fit both riser levels, steel tie rods and dowels without the scanner.
3. Confirm achievable camera field of view at the new working distance.
4. Verify OEM scanCONTROL face C geometry and blind M4 thread engagement with the real physical sensor; fit-check only.
5. Measure actual scanner optical standoff to the gripper-pad surface, check vibration/deflection and obtain approval for a separately anchored metal support.
