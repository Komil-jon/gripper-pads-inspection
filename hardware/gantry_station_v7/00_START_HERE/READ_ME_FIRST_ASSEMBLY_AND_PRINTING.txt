FINAL REVIEW PACKAGE, version 7 — 13 November 2026

WHAT IS FINALISED AT THE DIGITAL GEOMETRY LEVEL
 - The 8 V3/V6 existing-frame printable components remain UNCHANGED: 2 bottom plinths, 2 bottom bars, 2 top beam halves (uniform full-height butt joint), 2 flat centre splice plates.
 - Both original 232mm left/right columns remain unchanged in 03_EXISTING_COLUMNS_REFERENCE_DO_NOT_REPRINT.
 - The latest V6 bottom layouts and single-material UM3-compatible top plate are preserved.
 - Two NEW optional optical mounting sets are provided: laser face C fit-check/manufacturing guide, and camera clamp/arm with keeper/shim.

PRINT JOBS FOR ULTIMAKER 3 SINGLE EXTRUSION (215x215x200mm NOMINAL)
 01 PRINT_01_TWO_CENTERED_MOUNTING_BLOCKS: bottom plinths only
 02 PRINT_02_FRONT_CONNECTING_BAR_DIAGONAL: one 260mm connecting bar diagonally
 03 PRINT_03_BACK_CONNECTING_BAR_DIAGONAL: one 260mm connecting bar diagonally
 04 PRINT_04_TOP_BRIDGE_AND_FLAT_SPLICES: 2 halves and both horizontal splice plates
 05 PRINT_05_CAMERA_BRACKET_CLAMP_SHIM: three camera bracket components
 06 PRINT_06_LASER_FACE_C_FIT_CHECK_ONLY: 3D printed fit-check template, NOT operational load bracket

RECOMMENDED CURA SETTINGS (FOR FITTING/PROTOTYPING PLA)
 0.20mm layer, 4 wall lines, 15% gyroid for the 8 frame parts, 6 top and bottom layers, outer wall 25-30mm/s, ensure print sequence All at Once.
 For CAMERA arm / clamp use 20-30% gyroid, 4-5 walls, 6 top/bottom. A brim may help each tall narrow diagonal bar, but Cura's brim/forbidden margins can make a plate out of bounds. Verify each slice on the actual printer profile.
 For the LASER fit-check plate, 15-20% infill and 3-4 walls is sufficient for hole fit checking; do not use PLA/PETG as load-rated sensor support.
 All STL dimensions are millimetres, import at 100%; NO AUTO ARRANGE for prearranged plates.

STRUCTURAL & LASER LIMITATIONS
 Printed gantry as previously designed is about 288mm high. Conveyor top z=80mm, and pad top may be 95mm. OEM normal scanner measuring range=350..450mm from scanner reference to inspected top surface.
 Therefore for a 15mm pad, scanner optical reference should lie around 445..545mm above table, nominal 495mm; the 288mm printed bridge CANNOT directly hold scanner at correct height.
 Laser mounting must use a separate rigid metal support (e.g., two bench-anchored 2040 uprights and a metal crossbar/plate). THE PROVIDED LASER STL IS A FIT-CHECK TEMPLATE ONLY. Metal fabrication pattern must be validated against actual unit; printed frame cannot be certified to bear an 850g sensor.

CAMERA SYSTEM
 Generic camera bracket uses one 1/4-20 UNC adjustable bolt slot, plus four M4 holes for small lab cameras with compatible foot. Camera model, weight, cable exit and viewing angle remain unknown, and MUST be checked on real hardware before installation.
 The camera clamp sandwiches the central bridge/splice region; it requires the 12mm shim to fill the centre height gap, plus four M5 through-bolts and washers. Check fastening length and clearances physically; do not over-compress printed parts.

MECHANICAL FIT / CONVEYOR
 Column centre spacing=286mm, block inner gap approximately 238mm around measured 165mm conveyor. The 18mm lower crossbars top out at z~22mm, estimated conveyor underside is z~40mm; check cables, pulleys and body protrusions because belt width alone does not prove total machine clearance.
 Use existing base attachment holes, the column mounting bores, and M5 bores of lower bars. The 2 upper beam halves join at a FLAT full-profile seam, with both vertical side splice plates and optional 4mm dowels.

HOW TO ASSEMBLE
 1) Confirm already printed 232mm columns are undamaged; fit test column feet in low plinths before driving bolts.
 2) Bolt both plinths together using front/rear bottom bars, keeping under-belt section below conveyor and no mechanical obstruction.
 3) Join BOTH V3 bridge halves (not mixed with V2) using 2 side splice plates, fasteners and optional dowels. Attach to original columns only after validating column sockets.
 4) Add camera clamp + shim at bridge centre (light camera only), then adjust fore/aft using camera screw slot.
 5) Fit-check ONLY the laser hole-pattern plate against the sensor with the laser turned off and supported, using manufacturer approved mounting holes. In parallel fabricate an aluminium mounting plate and bench-anchored rigid upright based on optical height and load.
 6) Recheck all mechanical fasteners, load deflection, belt clearance, optical working distance and vibration before scanning.

DEFINITION OF 'FINAL'
 This is the consolidated fabrication package for the currently agreed base-free geometry, including clean interfaces and verified digital dimensions. It is NOT a physically validated production assembly; actual sensor mounting, camera fit, print bed brim clearance, load testing and dimensional tolerances require physical checks.
