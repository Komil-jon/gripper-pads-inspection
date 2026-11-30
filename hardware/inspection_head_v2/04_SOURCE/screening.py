"""Idealised bending screen of the actual green rear-section polygon, not FEA."""
from pathlib import Path
import json
from shapely.geometry import box, Polygon
from shapely.ops import unary_union

ROOT=Path(__file__).resolve().parents[1]
section=unary_union([
    box(-84,515,-44.5,525),box(-84,474,-76,525),
    Polygon([(-84,474),(-44.5,474),(-44.5,482),(-76,515),(-84,515)])])
area=section.area;cz=section.centroid.y;ix0=0.
for ring in [section.exterior,*section.interiors]:
    coords=list(ring.coords)
    for (x,z),(xx,zz) in zip(coords[:-1],coords[1:]):
        ix0+=(x*zz-xx*z)*(z*z+z*zz+zz*zz)/12
sign=1 if section.exterior.is_ccw else -1
ix=sign*ix0-area*cz*cz
assert ix>0
force=15.;length=85.5;E=1500.
report={
    'status':'idealised beam screening calculation only; NOT FEA or a load rating',
    'assumed_effective_E_MPa':E,'E_is_assumption_not_measured_filament_property':True,
    'assumed_vertical_point_load_N':force,'assumed_length_mm':length,
    'green_backbone_section_area_mm2':area,'green_backbone_Ix_mm4':round(ix,1),
    'section_centroid_Z_mm':round(cz,3),
    'ideal_solid_beam_tip_deflection_mm':round(force*length**3/(3*E*ix),4),
    'ideal_solid_beam_root_stress_MPa':round(force*length*max(525-cz,cz-474)/ix,3),
    'exclusions':['printed porosity and layer defects','joint slip and bolt preload','torsion',
                  'centre-bridge splice','columns and bench restraint','temperature and creep','dynamic belt vibration'],
    'interpretation':'The deep section makes a PLA prototype plausible; physical frame stiffness and creep determine suitability.'}
(ROOT/'03_REFERENCE/BEAM_SCREENING_NOT_A_LOAD_RATING.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
