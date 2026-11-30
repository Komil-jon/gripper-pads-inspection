"""Check existing splice-pin envelopes and moving hardware, beyond base build."""
from pathlib import Path
import importlib.util,itertools,json
import numpy as np
import trimesh

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('head',Path(__file__).with_name('build_head.py'))
h=importlib.util.module_from_spec(spec);spec.loader.exec_module(h)
report=json.loads((ROOT/'VALIDATION.json').read_text())
parts={i:h.cq.importers.importStep(str(next((ROOT/'04_SOURCE').glob(f'{i:02d}_*.step')))).val() for i in range(1,7)}
bolts=h.hardware();pins={f'splice_pin_{x}':h.cyl_y(x,495,5.,-26,26) for x in [-62,-35,35,62]}
# These envelopes come from V12's audited pin source, including the full 52 mm
# length. Actual pin ends are chamfered, so a straight cylinder is conservative.
pin_checks=0
for name,pin in pins.items():
    for i,p in parts.items():
        try:h.no_volume_intersection(pin,p)
        except AssertionError as e:raise AssertionError((name,'printed part',i,e))
        pin_checks+=1
    for name,b in bolts.items():h.no_volume_intersection(pin,b);pin_checks+=1
station=h.station_meshes();mesh_checks=0
for name,b in bolts.items():
    m=h.mesh(b)
    for sn,sm in station:
        overlap=np.minimum(m.bounds[1],sm.bounds[1])-np.maximum(m.bounds[0],sm.bounds[0])
        if np.any(overlap<=1e-5):vol=0.
        else:
            with np.errstate(divide='ignore',invalid='ignore'):
                vol=abs(trimesh.boolean.intersection([m,sm],engine='manifold').volume)
        assert vol<.02,(name,sn,vol)
        mesh_checks+=1
moving_checks=0
camera_bolts={n:b for n,b in bolts.items() if n.startswith(('M3','M4x30_release','M4_release_washer','DOWEL'))}
for dy,dz in itertools.product([-22,0,22],h.HEIGHTS):
    moved={i:p.translate((0,dy,dz if i in [4,5] else 0)) if i in [3,4,5] else p for i,p in parts.items()}
    for n,b in camera_bolts.items():
        b=b.translate((0,dy,dz))
        for i,p in moved.items():
            try:h.no_volume_intersection(b,p)
            except AssertionError as e:raise AssertionError((dy,dz,n,i,e))
            moving_checks+=1
    for n,b in bolts.items():
        if n.startswith('M5x30_camera_slide'):
            h.no_volume_intersection(b.translate((0,dy,0)),parts[1]);moving_checks+=1
for p in (ROOT/'01_PRINT').glob('*.stl'):
    m=trimesh.load_mesh(p)
    assert m.is_watertight and m.is_winding_consistent and m.volume>0,p
# Conservative upward connector/lead clearance, not a cable bend-radius model.
connector_keepout=h.box(-30,30,150,205,568,648)
for i,p in parts.items():h.no_volume_intersection(p,connector_keepout)
out={'status':'additional digital installation checks passed; no physical test',
     'splice_pin_source':'gantry_station_v12/04_ASSEMBLY_PINS/build_pins.py; cylinders D5 x52 at X[-62,-35,35,62], Z495, Y[-26,26]',
     'splice_pin_part_and_hardware_checks':pin_checks,'hardware_existing_bridge_mesh_checks':mesh_checks,
     'moving_camera_hardware_checks':moving_checks,'connector_keepout_mm':{'x':[-30,30],'y':[150,205],'z':[568,648]},
     'all_nine_individual_or_plate_STLs_closed':True,
     'limitations':'Does not include every installed screw, cable, physical tolerance, or deformation.'}
(ROOT/'INSTALLATION_AUDIT.json').write_text(json.dumps(out,indent=2)+'\n')
print(json.dumps(out,indent=2))
