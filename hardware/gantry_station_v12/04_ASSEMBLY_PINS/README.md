# V12 connecting pins — 20 requested pieces

20 November 2026. Sized from actual V7/V12 STL sections, with 0.20 mm nominal radial clearance in the tightest matching holes. All pins are round with small lead-in chamfers and no attached heads or breakaway feet. The mount pins have two cylindrical diameters because the new lower and old column holes differ.

**Print `PRINT_20_CONNECTING_PINS_UPRIGHT.stl` once for the requested 20 pieces.** The supplied positions are a print layout, not assembly positions. It contains twenty separate closed solids, with the bases at Z=0. Overall envelope is approximately 41.7 × 71.6 × 62 mm, fitting the UM3/S3/S5 with room for a brim. Import in millimetres at 100% scale and keep the orientation.

| Group | Quantity | Diameter | Length | Connection |
| --- | --- | --- | --- | --- |
| A | 8 | Ø5.4 lower / Ø4.9 upper | 29.5 mm total | Original column feet to the new tall bottoms: four per side |
| B | 4 | Ø4.0 | 30 mm | Two rectangular rods below the conveyor: one pin at each end |
| C | 4 | Ø5.0 | 52 mm | Two upper bridge halves joined through both centre splice plates |
| D | 4 | Ø5.7 | 62 mm | Platform sockets to original columns: two per side |
| E, separate optional file | 2 | Ø3.9 | 24 mm | Small blind alignment holes at the central bridge butt joint |

The upper bridge has **four splice-pin positions** (group C), and **two additional small dowel positions** at the centre butt joint (group E). Group E is not included in the requested 20. Its file is `OPTIONAL_2_CENTRE_SEAM_DOWELS_D3p9x24.stl`.

## Fit and placement

1. **A — mounts:** the Ø5.4 end goes 18 mm down into each Ø5.8 new-bottom bore; the Ø4.9 end projects 11.5 mm into the original column's Ø5.3 hole. Start with one of each diameter in the test file. The new-bottom bores run all the way through the 290 mm body: these short alignment pins have no built-in depth stop and can drop down the bore. Temporarily hold the depth or bond the lower ends at the intended depth for a permanent alignment fixture. They do not tension the mount. Keep the model's required metal fastening/clamping system; don't rely on these printed pins to clamp the column down. If M5 threaded rods occupy the same holes, use the rods instead of A in those holes.
2. **B — lower bars:** the receiver has Ø4.4 circular pin bores; the repository V7 bars have Ø5.4 holes at the same axes. Ø4.0 pins fit both, with approximately 1 mm exposed at the outside of the lower and several mm engagement into the inner socket wall. The pin centres are x = ±123, z = 13 mm in assembly coordinates; front/rear bar centres remain y = ±30 mm. Check the physical later bar print if it differs from the V7 reference.
3. **C — upper centre splice:** install both flat side splice plates on the bridge, then insert one pin at each x = −62, −35, +35, +62 mm at global z = 495 mm. Each passes through a 5 mm plate, the 38 mm-wide bridge, and the opposite 5 mm plate: 48 mm total stack, with a 52 mm pin leaving about 2 mm exposed per side. The bridge holes are Ø5.4, plate holes about Ø5.5. These are the four positions counted in your requested set.
4. **D — platform to columns:** use the upper two Ø6.1 holes in each original stand, at original-column z = 209 and 224 mm. The bridge socket's local z = 14 and 29 mm holes coincide at assembled z = 499 and 514 mm. The 62 mm pins traverse the 58 mm socket width, leaving about 2 mm exposed at each end.
5. **E — optional seam:** the bridge's two Ø4.3 blind-hole pairs are at y = ±10, local z = 9 mm. Each half has approximately 17.5 mm depth. A 24 mm dowel engages about 12 mm into each half, leaving end clearance. Four pins are not needed here: there are two actual dowel axes.

These parts provide fit/alignment and a prototype shear connection; clearance-fit plain pins have no positive axial retention. Use suitable metal bolts, washers and nuts where clamping or secure retention is required. The printed pins are not a replacement for the scanner's independent rigid metal load path. No structural rating or physical fit/load test has been performed.

## Print settings and first fit

Use `TEST_FIRST_ONE_OF_EACH_5_PINS.stl` first: one A, B, C, D and E. It is a small test batch, not an extra required assembly set. The test pins are the same sizes as the full set, so successful test pieces can be used.

Suggested starting settings for PLA / AA 0.4 mm: 0.15 mm layers, 100% infill, four wall lines, 25–30 mm/s, supports OFF, 5 mm brim, All at once. Use the loaded PLA profile's temperature, retraction and cooling defaults; retain small-layer cooling/minimum-layer-time controls. These upright layouts prioritise circular fit and support-free surfaces; layer-direction strength remains a limitation. Remove only the sacrificial brim and any first-layer lip. Don't force an oversize pin into a printed hole. If fitting needs adjustment, change diameter in the source; preserve length and axes rather than scaling the whole print plate.

Manufacturer guidance: [Cura brim settings](https://support.ultimaker.com/s/article/1667417985477), [small-part cooling and minimum layer time](https://support.ultimaker.com/s/article/1223410778876). The dimensions and settings above are this project's starting selections, not an UltiMaker load rating. Cura slicing and print duration remain unverified.

## Reproducible files and checks

- `build_pins.py`: creates all meshes and reads the real source STL hole sections; run with the same numpy/Shapely/matplotlib environment as the V12 builder.
- `pins.scad`: editable source for individual groups or the complete 20-pin plate.
- `INDIVIDUAL`: one pin of each type for replacing or reorienting individual pins.
- `PIN_INVENTORY.csv`: counts and sizes, including the separate optional group.
- `VALIDATION.json`: actual hole sections, source-file hashes, inscribed hole diameters, nominal pin clearances, and exported-STL closed-surface/component checks.
- `PRINT_LAYOUT.png`: top-view row/group identification. Group A occupies the first two rows, then B, C and D.
- `REFERENCE_FRAME_WITH_PINS_NOT_FOR_PRINT.stl`: frame, both splice plates, the 20 pins and two optional seam dowels in assembly positions. Existing camera/laser accessories remain in the earlier packages. This reference is not a single printable part.

Measured source compatibility is V12 lowers plus unchanged V7 columns, lower bars, bridge halves and splice plates. Physical print tolerances are not established by a nominal CAD clearance. All meshes are in millimetres.
