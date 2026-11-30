# C920 removable camera mount — revision 1

Designed on **30 November 2026** for the **Logitech HD Pro Webcam C920, M/N V-U0028, P/N 860-000334**, and the existing V7 bridge reused by the V12 inspection station. Eight printed parts form a bridge clamp, adjustable hanger and removable camera cassette. The original camera stays intact.

![Assembled CAD](03_REFERENCE/ASSEMBLED_VIEW.png)

## What it does

- Clamps around the existing central bridge and splice plates without drilling. A 12 mm centre shim fills the gap over the thinner central beam.
- Supports the camera's rigid outer housing in a contoured, padded cradle. Its folding monitor clip does not set the camera angle.
- Holds the camera facing straight down, with its wide image axis across the belt. Height adjusts **±20 mm** and fore–aft position **±22 mm** from the nominal assembly.
- Removes as a complete cassette using **one M4 hand screw**. Two steel dowels locate the cassette; one round hole and one short horizontal slot avoid binding from two tight round holes. The bridge clamp and adjustment screws remain in place.
- Provides cable tie slots and a tether eye. The lens/front glass remains uncovered; the front keeper is at least 6 mm behind the front-glass plane in the reference model.

This is a **digitally checked prototype**, not a physically proven fit. The detailed camera model is a community model, not an OEM tolerance drawing. Print the small fit coupons before committing to the full mount. There is no measured remounting accuracy, load rating or print-time claim.

![Housing cradle and lens opening](03_REFERENCE/CAMERA_CRADLE_UNDERSIDE.png)

## Open or print

| Folder | Use |
|---|---|
| `01_PRINT` | Eight individual STL parts in print orientation, plus three alternative combined print plates. Print one of these routes, not both. |
| `02_FIT_CHECK` | Left/right housing seats and a fastener-hole gauge; print these first. |
| `03_REFERENCE` | Assembled STEP, rotatable GLB and drawings. Reference assemblies are **not print plates**. |
| `04_SOURCE` | Editable individual STEP parts in assembly coordinates, generator, dimensions and render script. |
| `05_CAMERA_REFERENCE` | Original C920 STEP/FreeCAD model, source licence and verified provenance. |

**STEP and STL use millimetres. GLB uses metres.** The STEP assembly contains the mount, camera and nominal hardware. The GLB additionally shows the existing bridge/splice meshes in their station positions. The standalone unmodified camera STL retains its original source coordinates.

![Exploded CAD](03_REFERENCE/EXPLODED_VIEW.png)

## Check before printing the full set

1. Compare the physical top platform with the CAD: central beam **38 mm deep × 18 mm high**, front/back central splice plates giving an overall **48 mm depth × 30 mm height**. The clamp accepts that stack between Z485 and Z515. Check protruding real bolt heads and the area occupied by other fixtures too; the reference scene does not include every installed cable or fastener.
2. Print both housing coupons at 100% scale in the intended material. The seats reproduce the body-end contour with approximately **0.4 mm clearance per surface** and a small mesh guard. Try them gently against the camera ends. The full cradle includes clearance for the retained folding clip.
3. Test the hole gauge with the actual fasteners and dowels. Bottom row, viewed in its exported XY coordinates from left to right: **3.9, 4.0, 4.1, 4.2 mm**; top row: **3.4, 4.5, 5.6 mm**. Small printed holes may need careful finishing. The receiver needs snug fixed pins; the removable plate needs a free sliding fit.
4. Do not force a mismatched housing seat or hammer dowels into a thin printed part. Correct the seat clearance / pin bore and regenerate before printing the full set if the coupons do not fit.

## Printing

Start with **0.20 mm layers, 5 walls, 6 top/bottom layers and 40% infill**. These are starting settings, not a validated printer profile. PETG is suitable for a more durable mount if the printer is set up for it; PLA is useful for the first indoor fit prototype. Keep it away from heat and check clamp tightness after settling. Use the supplied bed orientation and 100% scale. A 5 mm brim fits within the nominal 215 × 215 mm build area for all three plates; check the usable area of the actual slicer profile.

Preview supports carefully: the rear cradle has contoured internal seats and the inverted hanger has slot/bridge features. Use removable support where the slicer identifies unsupported surfaces, and clear it fully from the housing seats, pin bores and nut pockets. Keep supports away from mating faces where possible. No slicing or physical print has been performed for this revision.

![Print plates](03_REFERENCE/PRINT_PLATES.png)

| Plate | Parts | Approximate occupied size, mm |
|---|---|---|
| A | 01 upper clamp, 02 underside keeper | 194 × 145 × 8 |
| B | 03 shim, 04 hanger, 05 receiver | 166 × 87 × 75 |
| C | 06 rear cradle, 07 quick plate, 08 front keeper | 181 × 102 × 18 |

## Hardware

See [BOM.csv](BOM.csv). Use real metal hardware; the hardware in the reference assembly is a clearance representation with no thread geometry.

| Item | Quantity | Position / detail |
|---|---:|---|
| M5 × 55 hex-head screw | 4 | Bridge clamp; M5 washers both ends and M5 nuts |
| M5 × 25 hex-head screw | 4 | Two fore–aft and two height screws; washers both ends and nuts |
| M5 nut / M5 washer | 8 / 16 | Standard approx. 8 mm AF nuts; washers OD10 mm, about 1 mm thick |
| M3 × 30 socket-head screw | 2 | Front keeper; head OD ≤5.5 mm, 0.5 mm washer and captive rear nut |
| M3 × 10 socket-head screw | 2 | Quick plate to cradle; head OD ≤5.5 mm, height ≤3 mm; **no washer** in counterbore |
| M3 nut / M3 washer | 4 / 2 | Nuts about 5.5 mm AF × 2.4 mm high; washers OD7 mm |
| M4 × 20 hand screw | 1 | Quick release; **head OD ≤16 mm, preferably 14 mm**; washer OD9 mm × 1 mm |
| M4 nut / M4 washer | 1 / 1 | Nut about 7 mm AF × 3.2 mm high; captive in receiver |
| Steel dowel, 4 × 12 mm | 2 | 7 mm inserted, 5 mm projecting from receiver |
| Dense silicone/rubber tape, about 0.5 mm | Small amount | Thin contact strips at the camera ends; avoid thick soft foam |
| Soft strap, 6–8 mm wide | 1 | Parks the original folding clip; keep clear of glass, hinges and cable exit |
| Cable ties / optional safety tether | As needed | Cable slack at cassette; strain relief on arm; tether before overhead use |

## Assemble

1. **Bridge clamp:** place 02 below the central bridge, 03 on the central beam between the splice plates, and 01 above. Fit four M5 × 55 screws at the outside corners, with washers and nuts. Centre it on the belt and tighten evenly by hand with a tool; stop before deforming the printed bridge. The shim must sit flat and the clamp must not rock.
2. **Hanger:** put the flange of 04 beneath the forward arm of 01. Fit two M5 × 25 screws through the long arm slots, with washers and nuts. Start at the slot centres. Leave only enough slack for adjustment.
3. **Receiver:** insert the M4 nut into the hex recess on the back of 05 before attaching it. Fit 05 on the camera-facing side of 04 using the two M5 × 25 screws through the height slots. Start at mid-height. The central opening gives access to the M4 nut. Install the dowels to **7 mm insertion / 5 mm exposed**, without splitting the receiver; use retaining adhesive only if needed, keeping it out of the sliding holes.
4. **Cassette:** insert the two M3 nuts into the side-loading pockets in 06, with the flats aligned to the pocket walls. Engage the small key on 07 with its cradle recess, then fit the two M3 × 10 screws from the counterbored rear face. The screw heads must sit below that mating face.
5. **Camera:** insert the two remaining M3 nuts into the end pockets of 06. Add thin dense tape at the contoured end contacts, leaving the camera's glass, microphones and cable exit clear. Seat the camera, with its original clip folded into the centre opening. Fit 08 using two M3 × 30 screws and washers. Tighten gently until the body is retained without movement; the bolts must not distort or mark the housing. The contoured front keeper retains the wider middle of the body. Park the folding clip using the soft strap through the two rear-cradle slots, without loading the clip hinge.
6. **Dock:** support the camera, align the round and slotted locating holes with the two pins, and slide the cassette back until its flat face seats against 05. Fit the M4 hand screw and washer through 07 into the captive receiver nut. Check that the faces meet and the cassette cannot rock before letting go.
7. **Cable and alignment:** give the camera a short service loop, then strain-relieve its cable at the arm slots. Add a loose safety tether from the cassette eye to the bridge eye. Keep all slack clear of the belt. Square the mount to the belt and level the platform before final tightening; no ball joint or independently adjustable pitch/roll joint is used.

To remove: support the cassette, undo the M4 hand screw completely from its nut, and pull the cassette forward at least 5 mm to clear both pins. Leave the M5 adjustment screws and bridge clamp untouched. Keep the loose screw/washer safe. Refit by seating on both pins before tightening the hand screw.

## Height, field of view and calibration

![Side dimensions](03_REFERENCE/SIDE_HEIGHT_AND_CLEARANCES.png)

The nominal front-glass datum is **X0, Y−129, Z430 mm**, with the belt surface assumed at **Z80 mm**: **350 mm above the belt**, or about 335 mm above a 15 mm pad. The front glass is a mechanical reference, not the true optical entrance pupil. At 78° diagonal field of view, a simple 16:9 pinhole estimate at 350 mm gives roughly **494 × 278 mm** coverage; lens distortion, focus and stream cropping change the result. This is a starting position, not a measured field of view.

Set the view using a ruler/checkerboard at the pad surface, adjust height and fore–aft position, then lock the four M5 adjustment screws. Keep the image wide axis across the belt; confirm the actual image direction in software. Where supported, lock focus and exposure after setup, use even diffuse lighting, and calibrate the **actual delivered stream resolution**. Record the final height and slot positions. After removing/replacing the cassette, verify a known mark and stop-line calibration before running positioning trials; repeatability has not yet been measured.

This mount carries the camera only. Keep the scanner on its own support and ensure its beam path and the pad travel path remain unobstructed on the real station. Check camera visibility with the scanner installed, not just with the bridge reference.

## Digital validation and limitations

[VALIDATION.json](VALIDATION.json) records eight valid, connected, watertight printed solids; zero nominal part/camera penetrations; clearance to the actual bridge/splice meshes; nominal fastener-envelope checks; and nine fore–aft/height combinations. The three plates fit the nominal bed envelope with a 5 mm brim. These checks do **not** establish strength, manufacturing tolerances, physical fit, vibration behaviour or remounting accuracy. Test the assembled mount by hand with the belt stopped, then verify repeatability using the camera before allowing automatic positioning.

Rebuild from the repository root with Python 3.12+ and [04_SOURCE/requirements.txt](04_SOURCE/requirements.txt):

```sh
python hardware/camera_mount_c920_v1/04_SOURCE/build_mount.py
python hardware/camera_mount_c920_v1/04_SOURCE/render_views.py
```

The original station files must be present. Source camera files are already included; `fetch_camera.py` re-fetches and verifies them if required. The generator contains the mechanical dimensions; `parameters.json` exposes selected datums and clearances, not a universal automatic redesign for arbitrary cameras or platforms. Recheck all geometry after edits. Regenerate checksums after rebuilding.

## Camera identification and source credit

- [Logitech model/part lookup](https://support.logi.com/hc/en-us/articles/360023207634-UVC-webcam-support-for-Mac-OS-10-4-9-and-later) matches C920, V-U0028 and 860-000334.
- [Logitech C920 guide](https://www.logitech.com/assets/45920/8/hd-pro-webcam-c920-quick-start-guide.pdf): nominal 94 × 71 × 43.3 mm including the clip, 162 g, tripod attachment.
- [Logitech specifications](https://support.logi.com/hc/en-gb/articles/17368441997847-C920-Technical-Specifications): 78° diagonal field of view and autofocus.
- Detailed external camera CAD: [sci-bots/logitech-c920](https://github.com/sci-bots/logitech-c920), crediting the original model by **Ahmet Taskiran**. Distributed there under the **MIT licence**; licence and provenance are included unchanged. This is a community reference, not a Logitech-endorsed model. Do not print the reference camera or reference metal hardware.
