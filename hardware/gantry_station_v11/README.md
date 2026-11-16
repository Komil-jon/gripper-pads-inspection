# Gantry station V11 — taller risers and camera/laser layout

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

This repository commit contains the layout specification and verified installer, **not yet the V11 binary STL/STEP assets**. Do not mistake the presence of this README for a complete CAD upload. The user's copy of the archive must be imported using the script below; the script avoids redundant copies of unchanged V7 components.

Run from the repository root, with the ZIP downloaded onto your Mac:

```bash
python3 hardware/gantry_station_v11/install_assets.py ~/Downloads/FYP_GANTRY_V11_CAMERA_CENTER_LASER_SIDE_TALL_RISERS.zip
git status --short
git add hardware/gantry_station_v11
git commit -m "Add V11 riser and camera-laser CAD assets"
git push origin main
```

The import script verifies the archive hash, skips unchanged V7 references and writes SHA-256 hashes for imported assets. It does not validate fit, load capacity or Cura slicing. **Do not upload the same 53-file ZIP and a second expanded copy to the repository.**

## Required physical checks

1. Check current plinth mating holes and existing stand interfaces against actual printed pieces.
2. Dry-fit both riser levels, steel tie rods and dowels without the scanner.
3. Confirm achievable camera field of view at the new working distance.
4. Verify OEM scanCONTROL face C geometry and blind M4 thread engagement with the real physical sensor; fit-check only.
5. Measure actual scanner optical standoff to the gripper-pad surface, check vibration/deflection and obtain approval for a separately anchored metal support.
