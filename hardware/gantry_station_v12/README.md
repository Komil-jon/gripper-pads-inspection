# V12 — one-piece lower stands with flush original-column joints

17 November 2026. This replaces the V11 lower-stand arrangement. Updated joining-pin holes to circular Ø4.4 mm bores, retaining the same centres and Y-axis alignment with the connecting rods.

Each side now has **one new 290 mm bottom + the existing 232 mm original column**. Omit the old 50 mm bottom plinth and both V11 120 mm riser pieces. The new bottom incorporates the cross-rod sockets. There is no intermediate base or riser joint.

**Assembly pins added 20 November 2026:** [20-piece connecting pin set](04_ASSEMBLY_PINS/) with eight stepped mount alignment pins, four lower-bar pins, four centre-splice pins and four platform-to-column pins, plus two separately supplied optional centre-seam dowels. Includes a single upright print STL, one-of-each fit test, editable source, measured hole audit and an assembled reference with pins.

The 290 mm height replaces 50 + 120 + 120 mm, retaining the V11 elevation: nominal top of the original bridge 528 mm, upper mounting holes approximately 495 mm. The scanner's optical datum still needs physical alignment.

| Interface | V12 |
| --- | --- |
| New bottom envelope | 94 × 92 × 290 mm |
| Original column foot | 94 × 92 mm, unchanged |
| Column joint | Flush footprint, no projecting lip |
| Connecting rods | Existing 260 mm rods, unchanged length |
| Rod centre spacing | 60 mm, reduced from 66 mm |
| Rod positions | y = −30 and +30 mm; each moved inward 3 mm |
| Socket section | 20.4 mm wide × 18.4 mm high |
| Rod end engagement | 11 mm, with 3 mm additional pocket depth |
| Four column fasteners per side | Original centres; new through clearance Ø5.8 mm for M5 |
| Left column bolt centres | x = −50, 0; y = ±29 mm |
| Right column bolt centres | x = 0, +50; y = ±29 mm |
| Rod pin interface | Circular Ø4.4 mm horizontal bore, x = ±20, z = 13 mm |

Local X coordinates above are the same as the original standalone column STL. Assembly column origins remain x = ±143 mm. No original column is scaled or modified.

## Print and assembly

### Combined upright S5 print file

`01_PRINT/PRINT_BOTH_BOTTOMS_UPRIGHT_S5_ROUND_HOLES.stl` contains both corrected full-size bottoms, bases on Z=0, upright, with a 20 mm gap. Combined model dimensions: 208 × 92 × 290 mm. With an 8 mm brim the nominal envelope is 224 × 108 × 290 mm, within the S5's 330 × 240 × 300 mm build volume. The two bodies intentionally remain separate closed components in one STL. Load at 100% scale, keep the supplied orientation and centre the group in Cura. Do not auto-arrange the bodies individually.

Recommended starting settings, assuming PLA and one AA 0.4 mm print core:

| Cura setting | Starting value |
| --- | --- |
| Printer | UltiMaker S5 |
| Material | Exact loaded PLA grade/brand profile |
| Layer height | Normal, 0.20 mm |
| Wall line count | 4 (about 1.6 mm with 0.4 mm line width) |
| Infill | 20% gyroid |
| Top/bottom thickness | 1.2 mm, 6 layers each |
| Print speed | 45 mm/s; outer walls 30 mm/s; initial layer 20 mm/s |
| Adhesion | 8 mm brim, no raft |
| Support | Normal, Everywhere, zigzag, 10% density, 60° overhang angle |
| Same-material support gap | 0.20 mm Z gap; leave other interface settings at profile defaults |
| Support extruder | Same PLA extruder as model, for single-material printing |
| Small pin holes | Block supports inside the Ø4.4 mm pin bores; inspect bridging in Preview |
| Temperatures, fan, retraction | Matching PLA profile defaults |
| Print sequence | All at once |

Supports are recommended under the larger horizontal window roofs and rod-socket roofs. In Preview, inspect these areas and make sure small pin bores are clear. Select the correct physical print core and material on both the machine and in Cura. Slice and save the resulting printer job (normally UFP) to the USB drive; the STL itself is the Cura input. Print duration and material use need Cura slicing and have not been estimated. These are prototype starting settings, not a strength rating.

Manufacturer references: [S5 build volume and file formats](https://ultimaker.com/3d-printers/s-series/ultimaker-s5/), [Cura support placement](https://support.ultimaker.com/s/article/1667417606331), [UltiMaker PLA guidance](https://support.ultimaker.com/s/article/1667337611872).

1. First print a 30 mm coupon from `02_FIT_CHECK`. Check the actual rod ends, plain joining pins and M5 fit. The rod section and pin centres were checked against the repository's V7 bars. The later V10 bar/pin file was unavailable for local inspection: verify those physical prints with the coupon. The circular Ø4.4 mm pin bore accepts nominal D3.9 plain pins; the full hole alignment and retention remain a physical fit check. Do not substitute the older D5 pins in this smaller bore.
2. Print one LEFT and one RIGHT model from `01_PRINT`. They are individual watertight solids. Their 290 mm height fits an **Ultimaker S5 upright**; it exceeds the 200 mm Z travel of an Ultimaker S3/3. No S3/3 full-size plate is supplied. Keep the full-size parts upright for the intended bore orientation. Start with 0.2 mm layers, 4–5 walls and 20–25% infill; inspect Cura's bridging at the window tops and sockets. Brim and slicing remain to be checked on the selected printer/material.
3. Place the rods in the inward-facing sockets of the new bottoms, at the reduced spacing. Use the plain joining pins after checking fit and retention. Existing 24 mm pins can sit recessed; a removable longer metal pin/rod can be considered after measuring the actual channel/bar fit. Pins locate the crossbars; use suitable bolting/bench restraint for structural retention.
4. Bolt the original column directly to the top of its matching new bottom with four M5 through-fasteners, washers and locking nuts per side. The bore path is continuous and accessible from the underside. Verify fastener length against the 290 mm lower plus original foot thickness and washer/nut stack. Alignment dowels between V11 risers are no longer used.
5. Reuse the existing bridge/camera accessories. The old plinths and all V11 risers are excluded from the V12 assembly reference.

The lower uses four broad continuous corner rails and perimeter ties rather than a stacked modular joint. The top plate and bottom retain the exact column footprint. The open windows reduce material; side bracing and structural stiffness need lab evaluation.

## Files and verification

- `01_PRINT`: the two full-size stand parts and a combined S5 print layout. Print either the combined file once or each individual file once; do not print all three files.
- `02_FIT_CHECK`: optional short coupons, not assembly components.
- `03_REFERENCE`: the updated assembled STL and preview images; do not print the assembled STL.
- `model.scad`: editable parametric constructive CAD; select LEFT or RIGHT before exporting.
- `build_model.py`: reproducible STL/drawing builder, requires numpy, Shapely ≥2.1 and matplotlib. Run from any folder with Python.
- `VALIDATION.json`: dimensions, edge counts, connected components, winding and interface coordinates checked on exported STL bytes. Each new full-size STL and coupon is closed with one connected component and consistent winding. The circular pin openings are checked on all six affected wall faces for a 4.4 mm diameter, 96-sided circular profile and the intended centre.

Nominal footprint and original bolt positions were checked against the actual original STL meshes. The assembly uses the repository V7 rods moved inward by 3 mm. It is a geometric prototype: physical fits, Cura slicing, deflection, fastener access and stability are untested. The existing requirement for independently anchored metal support of the approximately 850 g scanner still applies; this update does not establish a load rating for the printed stand.

V7 and V11 files are retained as historical references. Use V12 for the revised lower sections.
