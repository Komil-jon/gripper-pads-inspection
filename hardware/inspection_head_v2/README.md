# Shared C920 + scanCONTROL head — V2

**30 November 2026 · six printed parts · PLA structural prototype**

This revision gives the camera and scanCONTROL **one common bridge base**, with the camera upstream and the scanner on the opposite side. It replaces the eight-part camera-only mount with six printed parts **including the scanner interface**. The existing station, camera and scanner stay intact.

![Shared inspection head](03_REFERENCE/SHARED_HEAD_ASSEMBLED.png)

## What changed and why

| Part | What is combined / retained | Reason |
|---|---|---|
| 01 Shared bridge base + shim | Camera arm, centre shim and deep scanner backbone in one print | One datum for both devices; 10 mm deck and 51 mm-deep rear section resist bending |
| 02 Underside keeper | Separate flat clamp plate | Fits around the already assembled bridge and spreads the load |
| 03 Indexed camera hanger | Old L hanger and receiver in one print | Removes a sliding joint; five height positions replace continuous height adjustment |
| 04 C920 cassette | Rear body cradle, full-width backing and release plate in one print | Removes two M3 joints and provides a broad printing face |
| 05 C920 front keeper | Separate contoured keeper | Captures the camera housing without forcing it through a closed cage |
| 06 Scanner broad-side panel | Separate flat panel, bolted to 01 at six points | Prints the sensor mating face flat and leaves access to the real mounting screws |

The scanner panel is part of the **same mount**, rather than a separately supported scanner bracket. Fusing it into 01 would put a large mounting face across an awkward print orientation and make the whole part taller and harder to finish. These two structural pieces are joined by six metal through-bolts in two rows; no printed screw threads carry the scanner.

The camera still removes with one hand screw. Its pins now stay in the camera cassette, so selecting another height does not require pulling press-fit pins out of the receiver.

![Six-part assembly](03_REFERENCE/SIX_PART_EXPLODED.png)

## Can PLA do this?

**A PLA version is plausible; it has not been load-tested.** The instruments alone are about 1.01 kg (camera 162 g, scanner about 850 g), roughly 10 N before the printed mount and cables. Material, layer adhesion, section depth, bolt bearing, the bridge centre joint, column restraint and long-term movement all matter. Correct orientation helps; infill alone does not establish capacity.

The six CAD volumes would contain about **1.23 kg of PLA if all were completely solid**. The suggested partially filled camera parts reduce that total, but the complete head is still over 2 kg once both instruments and hardware are included. Weigh the real assembly; do not evaluate the old bridge using the scanner's 850 g alone.

The base has a continuous outer keel, a sloping lower rib and three full-depth bolt pads. Together with the flat scanner panel, these give a deep section rather than a thin unsupported arm. The underside slope grows inward at approximately 45 degrees in the supplied inverted print pose. The panel's mounting screws have recessed heads so they do not bear against the scanner housing.

The simple [beam screening estimate](03_REFERENCE/BEAM_SCREENING_NOT_A_LOAD_RATING.json) illustrates the benefit of the deeper section under an assumed 15 N vertical load and assumed effective modulus. **It omits torsion, bolt slip, the bridge/splices, columns, layer defects, temperature and creep. It is not FEA or proof that the complete station is stiff enough.** The actual frame may dominate movement.

The earlier V7/V11/V12 metal-support warnings arose because scanner support on this printed frame was unverified. This revision prepares a PLA option for testing; it does not turn those warnings into a measured load rating. **Use an inert dummy first. Do not suspend the real scanner from this revision until the assembled frame passes the load, creep and movement checks in [LOAD_TEST.md](LOAD_TEST.md).** If those checks fail, a metal backbone/support remains the next option.

## Files and printing

**S5-only download:** [05_S5_PRINT_SET](05_S5_PRINT_SET/) arranges the same six new parts onto **two S5 plates**. Print each plate once. [Full station STL](03_REFERENCE/FULL_STATION_WITH_CAMERA_SCANNER_NOT_FOR_PRINT.stl) shows the existing frame and pins together with the complete head, camera, scanner envelope and hardware; it is a multi-body viewing reference, not a print plate.

- `01_PRINT`: six individual parts in their intended bed orientation, plus three alternative combined plates. Print the individual route **or** the plates, once each.
- `02_FIT_CHECK`: camera seats, fastener gauge and a **2 mm scanner hole-pattern coupon**. The scanner coupon is not a support.
- `03_REFERENCE`: assembled STEP, rotatable GLB, views, scanner envelope and the screening estimate. Assemblies/envelopes are not printable mount parts.
- `04_SOURCE`: individual assembly-coordinate STEP files, generator and renderer. The original detailed C920 source and its licence remain in [camera_mount_c920_v1](../camera_mount_c920_v1/05_CAMERA_REFERENCE/).

**STL/STEP: mm. GLB: metres.** The scanner model is a conservative **69 × 170 × 73 mm envelope reconstructed from the OEM drawing**, not a detailed manufacturer CAD model. It reserves space and mounting-hole positions; connector housings, raised pads, cable bends and protective windows are not represented in detail.

![Bed orientations](03_REFERENCE/PRINT_ORIENTATIONS.png)

| Plate | Contents | Printer |
|---|---|---|
| A | 01 shared base, top face on bed; shim and ribs grow upward | **S5**; long axis along the 330 mm bed direction |
| B | 02 underside keeper + 06 scanner panel, flat on bed | UM3 / nominal 215 mm square bed |
| C | 03 camera hanger, 04 cassette, 05 keeper | UM3 / nominal 215 mm square bed |

The large base needs the S5; it is deliberately kept in one piece rather than split across its load path. The generated validation lists the exact bed envelopes including a 5 mm brim. Check the actual printer profile, excluded regions, adhesion and layer preview before printing. No slicer run or real print has been performed for V2.

For a first structural test use dry, sound **PLA**, 0.20 mm layers, a 0.4 mm nozzle, **6 perimeters**, 8 top/bottom layers and **100% infill for 01, 02 and 06**. Use 50% infill for the camera parts, with solid regions around fasteners. These are starting settings, not validated material/process specifications. Use the filament maker's bonding/temperature settings rather than maximising speed. Do not treat the material's heat-deflection temperature as a safe operating temperature; keep this indoor fixture away from heat sources and direct sun.

Keep the supplied poses. The base's deck lies in the layer plane, the panel is flat, and the camera cassette rests on a full-width rear face. Check short bridges over horizontal bores, nut recesses and the camera seats. Add local removable support only where the actual layer preview needs it; avoid filling locating bores and mounting faces with support. Clean seats carefully, keeping flat faces flat. Do not scale parts to fix hole fit.

## Fit checks before assembly

1. Verify the central bridge is the V7 section used in V12: beam 38 mm deep × 18 mm high, central splice stack about 48 mm deep × 30 mm high. Check the actual central splice pins and bolts too. Reuse the assembled frame; do not print another station.
2. Try the camera's left/right end coupons against the physical C920. Use approximately 0.5 mm dense silicone/rubber strips at the contact bands, adjusting their thickness so the keeper retains the housing gently without distortion. Do not put tape over the front glass, microphones, indicators or cable exit.
3. Test the actual 4 mm pins and fasteners with the hole gauge. Its bottom row is 3.9/4.0/4.1/4.2 mm; top row 3.4/4.5/5.6 mm. The cassette needs snug fixed pins; the receiver needs a sliding fit. Carefully finish undersized holes, keeping their centres and the receiver slot shape.
4. Hold the 2 mm scanner coupon against the **170 × 73 mm broad mounting side**, with the front measurement side at the coupon's h=0 edge. Check all three holes and handedness. The pattern is `(s,h) = (5.5,18), (77,63), (160,5) mm` from OEM Figure 12. The old V7/V11 files called this long-side pattern `FACE_C`; **do not use that label to select a physical face**. This design follows the depicted broad-side profile, not the separate short end-face pattern.
5. Check plate 06 is flat, its recessed M5 heads finish **below** the mating face, and the real sensor's raised bearing pads meet correctly. Keep the manufacturer's optical openings and connectors clear. Printed profile/envelope checks do not establish the physical fit of an expensive instrument.

## Assemble

Use [BOM.csv](BOM.csv) for quantities. Metal bolts, nuts, washers and pins are normal hardware, not printed objects. No metal fabrication is required by this PLA prototype.

1. Put 02 under the bridge. Place 01 over it, with the integral shim over the thinner central beam; the long ribbed arm points downstream. Use four M5 × 60 hex-head screws at X±64, Y±34 mm, with washers both ends and nuts. Centre on the belt, seat all faces, and tighten evenly without crushing the original bridge. Secure the complete station against tipping or sliding before any load test.
2. Seat 06 against the rear arm's three pads. Insert six **M5 × 55 socket-head screws from the sensor side**, through the recessed holes. Use an OD12 mm washer and M5 nut on the outside of 01. Heads must sit below the scanner mating face. Do this before fitting any scanner/dummy. The two bolt rows are Z484 and Z518; stations along the belt are Y60, Y115 and Y165 mm. Do not apply generic metal-joint torque to printed parts.
3. Fit 03 under the camera arm with two M5 × 30 hex-head screws, washers both ends and nuts. Start at the slot centres. This gives ±22 mm continuous fore–aft adjustment. The main bridge clamp stays fixed.
4. Put five M4 nuts into the back pockets of 03. A small strip of tape across the rear recesses can retain the unused nuts. Fix two 4 × 12 mm steel dowels in the cassette 04: **7 mm inserted, 5 mm exposed**. Ream a snug bore or use a small amount of retaining adhesive if needed; do not hammer pins into PLA or let adhesive enter the receiver holes.
5. Seat the C920 in 04, with thin dense contact strips and its original clip folded into the centre opening. Fit 05 using two M3 × 30 socket-head screws, 0.5 mm washers and captive M3 nuts. Tighten only until the housing is held without movement or deformation. Use the 6–8 mm soft strap to park the folding clip without loading its hinge.
6. Select one receiver hole pair, seat the cassette's pins fully and fit the **M4 × 30 hand screw**, OD9 washer and that level's nut. Use a hand-screw head **14 mm preferred, no more than 16 mm diameter**. The middle pair is nominal; each adjacent pair changes height by 10 mm. The camera body must not rock. Support the cassette whenever releasing its screw, then draw it forward at least 5 mm to clear the pins. The hand screw and washer are removable, not captive.
7. Give the camera cable a service loop, then strain-relieve it on the arm. Fit independent slack tethers for the camera cassette and scanner/dummy to suitable fixed frame/bench points. Check the real scanner's upward connector space and cable bend radii; do not let scanner cable weight torque the sensor or contact the belt.
8. Perform the inert-dummy checks in [LOAD_TEST.md](LOAD_TEST.md). The scanner attaches **only through its three designated M4 mounting holes**, not by clamping its casing and not through protective-shield holes. Follow the actual unit's manual for mounting and torque.

### Scanner screw engagement

The panel is 10 mm thick. The nominal stack is **M4 × 16 screw + two 1 mm outer washers**, giving **4 mm engagement** in a **5 mm-deep blind hole**, with 1 mm nominal bottom clearance. Three screws need six washers in total. Measure the real screw length, washer stack and printed thickness before insertion; adjust the washer stack if necessary so the screw never bottoms. Do not test this by forcing a screw against the hole bottom. The OEM mounting instructions call for a flat mounting surface and prohibit casing clamps.

## Height, direction and pipeline calibration

![Station context](03_REFERENCE/STATION_CONTEXT.png)

- Camera front glass: nominal `(X,Y,Z) = (0,−129,430) mm`. Height positions move it to Z410/420/430/440/450 mm. With the belt datum Z80, this is 330–370 mm above the belt. The wide image axis is across the belt.
- Scanner measurement-zero plane: nominal Z495 mm. A 15 mm pad on the Z80 belt has a top at Z95, giving **400 mm nominal working distance**, within the OEM standard 350–450 mm range. The zero plane is an OEM mechanical datum, not an assumed lens centre.
- Scanner long body axis is along conveyor Y; laser line is across conveyor X. Nominal laser-line Y is +55 mm, giving **184 mm camera-centre to laser-line separation** at the middle camera slide setting. Fore–aft camera adjustment changes this separation.
- At 400 mm working distance the nominal laser-line width is about **100 mm**. Centre the specimen within that measurement strip; this does not cover the entire belt width.
- This is a two-stage view: the camera sees the approach region and the scanner measures farther downstream. Do not assume the camera can observe the entire scan zone. Calibrate the actual stop-line-to-laser distance and software movement offset after assembly; do not retain the earlier provisional 100 mm offset.
- Lock the camera focus/exposure where supported, use even diffuse lighting and calibrate the delivered stream resolution. Verify a reference mark after every cassette removal, height change or fore–aft adjustment.
- The scanner's pitch/roll are fixed by the flat panel and square bridge. Do not tilt the instrument to compensate for a height error; verify the actual optical datum and pad surface on the assembled station.

## What has and has not been checked

[VALIDATION.json](VALIDATION.json) records closed, connected meshes for all six parts; pairwise part/camera/scanner-envelope checks; clearance to the actual existing bridge/splice meshes; nominal hardware envelopes; 15 camera height/fore–aft combinations; a conservative near-sensor optical keep-out; cassette withdrawal; and nominal bed envelopes. These are geometric checks, not physical test results. Whole-frame stiffness, layer quality, creep, vibration, scanner fit and calibration repeatability remain unmeasured.

[INSTALLATION_AUDIT.json](INSTALLATION_AUDIT.json) adds checks against the existing 52 mm centre-splice pins, fasteners against the bridge meshes, moving camera hardware and an upward connector clearance envelope. Keep the real cables and any differently sized installed fasteners clear too.

The detailed camera reference is the same MIT-licensed community C920 model credited in V1. Do not duplicate or print the camera reference as a fixture part. Rebuild from the repository root using the pinned environment in [requirements.txt](04_SOURCE/requirements.txt):

```sh
python hardware/inspection_head_v2/04_SOURCE/build_head.py
python hardware/inspection_head_v2/04_SOURCE/screening.py
python hardware/inspection_head_v2/04_SOURCE/audit_installation.py
python hardware/inspection_head_v2/04_SOURCE/render_head.py
```

The V1 sources and existing station meshes must be present. Edit the generator for a different station or optical datum; this is not an automatic universal mount generator. Regenerate checksums after changes.

## Primary references

- [Micro-Epsilon scanCONTROL 2700 manual](https://www.micro-epsilon.pl/download/man--scancontrol-2700--en.pdf): mounting instructions p20; LLT2700-100 dimensions Fig12 p27; measuring geometry Fig14 p29. These drawings determine the new pattern and orientation.
- [Micro-Epsilon 2700 datasheet](https://www.micro-epsilon.pl/download/dat--scanCONTROL-2700--en.pdf): about 850 g for the 100 model, standard 350–450 mm measuring range.
- [Prusament PLA technical sheet](https://prusament.com/wp-content/uploads/2022/10/PLA_Prusament_TDS_2021_10_EN.pdf): illustrates process-dependent printed properties, layer adhesion and thermal limitations. It does not certify this design or the lab's filament.
- [Logitech C920 guide](https://www.logitech.com/assets/45920/8/hd-pro-webcam-c920-quick-start-guide.pdf) and [camera CAD source/licence](../camera_mount_c920_v1/05_CAMERA_REFERENCE/PROVENANCE.json).
