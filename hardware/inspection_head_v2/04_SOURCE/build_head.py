"""Shared C920 + scanCONTROL head, six printed parts. Units mm.

CAD prototype only: geometry checks are not structural certification.
The scanner is a conservative envelope reconstructed from OEM Fig 12, not OEM CAD.
"""
from pathlib import Path
import importlib.util, itertools, json, math, sys
import numpy as np
import trimesh

ROOT=Path(__file__).resolve().parents[1]
REPO=ROOT.parents[1]
V1=REPO/'hardware/camera_mount_c920_v1'
spec=importlib.util.spec_from_file_location('camera_v1',V1/'04_SOURCE/build_mount.py')
v=importlib.util.module_from_spec(spec);spec.loader.exec_module(v)
cq=v.cq
box=v.box; rounded=v.rounded; cyl_y=v.cyl_y; cyl_z=v.cyl_z
slot_y=v.slot_y; slot_z=v.slot_z; hex_y=v.hex_y; hex_z=v.hex_z
mesh=v.as_mesh; normalise=v.normalise
PRINT=ROOT/'01_PRINT'; REF=ROOT/'03_REFERENCE'; FIT=ROOT/'02_FIT_CHECK'
for d in [PRINT,REF,FIT]:d.mkdir(parents=True,exist_ok=True)
HEIGHTS=[-20,-10,0,10,20]
CAMERA_DATUM=np.array([0.,-129.,430.])
SCANNER_Y0=34.5
SCANNER_Z0=495.
OEM=[(5.5,18.),(77.,63.),(160.,5.)]
WEB_ROWS=[484.,518.]
WEB_STATIONS=[60.,115.,165.]

def cyl_x(y,z,d,x0,x1):
    return cq.Solid.makeCylinder(d/2,x1-x0,cq.Vector(x0,y,z),cq.Vector(1,0,0))

def hex_x(y,z,af,x0,x1):
    return hex_z(0,0,af,0,x1-x0).rotate((0,0,0),(0,1,0),90).translate((x0,y,z))

def yz_plate(x0,x1,y0,y1,z0,z1,r=3):
    return cq.Workplane('XY').box(x1-x0,y1-y0,z1-z0).edges('|X').fillet(r).val().translate(((x0+x1)/2,(y0+y1)/2,(z0+z1)/2))

def extrude_xz(points,y0,y1):
    w=cq.Wire.makePolygon([cq.Vector(x,y0,z) for x,z in points+[points[0]]])
    return cq.Solid.extrudeLinear(w,[],cq.Vector(0,y1-y0,0))

def create_parts():
    old,camera,head,clearance=v.make_parts()
    # One common clamp: camera upstream, scanner downstream. Integrated centre shim.
    cap=rounded(-72,72,-42,42,515,525)
    cap=cap.fuse(rounded(-42,42,-103,-30,515,525))
    cap=cap.fuse(box(-84,-44.5,30,214.5,515,525))
    # A 45-degree underside grows inward during inverted printing: no horizontal
    # closing shelf needs to be printed over the hollow rear arm.
    keel=box(-84,-76,43,214.5,474,525)
    lower=extrude_xz([(-84,474),(-44.5,474),(-44.5,482),(-76,515),(-84,515)],43,214.5)
    cap=cap.fuse(keel,lower)
    for y in WEB_STATIONS: cap=cap.fuse(box(-84,-44.5,y-10,y+10,474,525))
    # Scanner plane starts just behind the bridge; clear its envelope explicitly.
    cap=cap.cut(box(-34.5,34.5,30,43,514,526))
    cap=cap.cut(box(-44.5,-34.5,24.5,43,514,526)) # let the separate flat panel pass the deck
    cap=cap.fuse(rounded(-18.4,18.4,-18.4,18.4,503,515,1))
    for x,y in itertools.product([-64,64],[-34,34]):cap=cap.cut(cyl_z(x,y,5.6,473,526))
    for x in [-27,27]:cap=cap.cut(slot_z(x,-69,50,5.6,514,526))
    for x in [-34,34]:cap=cap.cut(slot_z(x,-94,10,3.6,514,526))
    for y,z in itertools.product(WEB_STATIONS,WEB_ROWS):cap=cap.cut(cyl_x(y,z,5.6,-85,-43.5))
    cap=cap.cut(cyl_x(40,513,12.,-85,-44.5)) # access/clearance for first OEM M4 head and washers
    cap=cap.cut(cyl_z(0,-29,4,514,526)).clean()
    # Separate flat underside is essential for fitting around the assembled bridge.
    keeper=rounded(-72,72,-42,42,475,485)
    keeper=keeper.cut(box(-44.5,-34.5,24.5,43,474,486))
    for x,y in itertools.product([-64,64],[-34,34]):keeper=keeper.cut(cyl_z(x,y,5.6,474,486))
    # Receiver and L hanger are one print. Pin pairs index five heights; a solid
    # backplate replaces the old continuously sliding height interface.
    receiver=box(-38,38,-99,-83,422,515).fuse(box(-40,40,-91,-55,507,515))
    for x0 in [-40,35]:
        w=cq.Wire.makePolygon([cq.Vector(x0,-83,442),cq.Vector(x0,-83,507),cq.Vector(x0,-57,507),cq.Vector(x0,-83,442)])
        receiver=receiver.fuse(cq.Solid.extrudeLinear(w,[],cq.Vector(5,0,0)))
    for x in [-27,27]:receiver=receiver.cut(cyl_z(x,-69,5.6,506,516))
    for dz in HEIGHTS:
        receiver=receiver.cut(cyl_y(-16,476+dz,4.15,-99.1,-90.9))
        receiver=receiver.cut(slot_y(16,476+dz,5.,4.15,-99.1,-90.9,horizontal=True))
        receiver=receiver.cut(cyl_y(0,470+dz,4.5,-100,-82))
        receiver=receiver.cut(hex_y(0,470+dz,7.3,-86.4,-82.9))
    receiver=receiver.clean()
    # Rear cradle + release plate + full-width print backing become one part.
    # The broad rear face is its bed face; no two separately printed halves join.
    local_rear=old[6][1].translate(tuple(-CAMERA_DATUM))
    local_rear=local_rear.fuse(box(-23,23,15.5,22,17,30)) # fill obsolete M3 bores/nut/key pockets
    cassette=local_rear.fuse(rounded(-62,62,22,30,12,30,1.5),rounded(-23,23,22,30,14,56,1.5))
    for x in [-16,16]:cassette=cassette.cut(cyl_y(x,46,4.,22.8,30.1))
    cassette=cassette.cut(cyl_y(0,40,4.5,21,31)).cut(cyl_y(0,51,4.,21,31)).clean()
    cassette=cassette.translate(tuple(CAMERA_DATUM))
    # Broad-side A/B profile, NOT the shorter face C. The old V7/V11 filenames
    # called this pattern face C; source Fig 12 makes that naming unreliable.
    panel=yz_plate(-44.5,-34.5,30,214.5,474,580) # clear the existing splice pins ending at Y26
    for s,h in OEM:panel=panel.cut(cyl_x(SCANNER_Y0+s,SCANNER_Z0+h,4.6,-45.5,-33.5))
    for y,z in itertools.product(WEB_STATIONS,WEB_ROWS):
        panel=panel.cut(cyl_x(y,z,5.6,-45.5,-33.5)).cut(cyl_x(y,z,9.4,-40.,-34.4))
    # A tether is outside the body envelope and above its back surface.
    panel=panel.cut(cyl_x(34.5,574,4.,-45.5,-33.5)).clean()
    parts={1:('SHARED_BRIDGE_BASE_AND_SHIM',cap),2:('BRIDGE_UNDERSIDE_KEEPER',keeper.clean()),
           3:('INDEXED_CAMERA_HANGER',receiver),4:('C920_ONE_PIECE_CASSETTE',cassette),
           5:('C920_FRONT_KEEPER',old[8][1]),6:('SCANNER_BROAD_SIDE_PANEL',panel)}
    # Conservatively reserve the entire OEM external box; no internal optics CAD.
    scanner=box(-34.5,34.5,34.5,204.5,495,568)
    for s,h in OEM:scanner=scanner.cut(cyl_x(SCANNER_Y0+s,SCANNER_Z0+h,4.,-34.6,-29.5))
    return parts,camera,scanner.clean(),clearance

def pose(i,s):
    if i in [1,3]:s=s.rotate((0,0,0),(1,0,0),180)
    elif i==4:s=s.rotate((0,0,0),(1,0,0),-90)
    elif i==6:s=s.rotate((0,0,0),(0,1,0),-90)
    if i in [1,6]:s=s.rotate((0,0,0),(0,0,1),90)
    return normalise(s)

def hardware():
    out={}
    def add(n,s):out[n]=s.clean()
    def wz(x,y,od,id,z0,z1):return cyl_z(x,y,od,z0,z1).cut(cyl_z(x,y,id,z0-.1,z1+.1))
    def wx(y,z,od,id,x0,x1):return cyl_x(y,z,od,x0,x1).cut(cyl_x(y,z,id,x0-.1,x1+.1))
    for k,(x,y) in enumerate(itertools.product([-64,64],[-34,34])):
        add(f'M5x60_bridge_{k}',cyl_z(x,y,5.,466,526).fuse(hex_z(x,y,8.,526,529.5)))
        add(f'M5_bridge_washer_top_{k}',wz(x,y,10,5.4,525,526))
        add(f'M5_bridge_washer_lower_{k}',wz(x,y,10,5.4,474,475))
        add(f'M5_bridge_nut_{k}',hex_z(x,y,8,470,474).cut(cyl_z(x,y,5.15,469.9,474.1)))
    for k,x in enumerate([-27,27]):
        add(f'M5x30_camera_slide_{k}',cyl_z(x,-69,5.,496,526).fuse(hex_z(x,-69,8.,526,529.5)))
        add(f'M5_slide_washer_top_{k}',wz(x,-69,10,5.4,525,526))
        add(f'M5_slide_washer_lower_{k}',wz(x,-69,10,5.4,506,507))
        add(f'M5_slide_nut_{k}',hex_z(x,-69,8,502,506).cut(cyl_z(x,-69,5.15,501.9,506.1)))
    for k,(y,z) in enumerate(itertools.product(WEB_STATIONS,WEB_ROWS)):
        add(f'M5x55_scanner_panel_{k}',cyl_x(y,z,5.,-95,-40).fuse(cyl_x(y,z,8.5,-40,-35)))
        add(f'M5_panel_washer_{k}',wx(y,z,12,5.4,-85,-84))
        add(f'M5_panel_nut_{k}',hex_x(y,z,8,-89,-85).cut(cyl_x(y,z,5.15,-89.1,-84.9)))
    for k,(s,h) in enumerate(OEM):
        y,z=SCANNER_Y0+s,SCANNER_Z0+h
        add(f'M4x16_scanner_OEM_{k}',cyl_x(y,z,4.,-46.5,-30.5).fuse(cyl_x(y,z,7.,-50.5,-46.5)))
        add(f'M4_scanner_washer_pair_{k}',wx(y,z,9,4.3,-46.5,-44.5))
    for k,x in enumerate([-55,55]):
        add(f'M3x30_camera_keeper_{k}',cyl_z(x,-129,3.,435.5,465.5).fuse(cyl_z(x,-129,5.5,432.5,435.5)))
        add(f'M3_keeper_washer_{k}',wz(x,-129,7,3.3,435.5,436))
        add(f'M3_keeper_nut_{k}',hex_z(x,-129,5.5,457.3,459.7).cut(cyl_z(x,-129,3.15,457.2,459.8)))
    for dz in HEIGHTS:
        add(f'M4_height_nut_{dz+20}',hex_y(0,470+dz,7,-86.3,-83.1).cut(cyl_y(0,470+dz,4.15,-86.4,-83.)))
    add('M4x30_release_OD14',cyl_y(0,470,4.,-108,-78).fuse(cyl_y(0,470,14.,-113,-108)))
    add('M4_release_washer',cyl_y(0,470,9.,-108,-107).cut(cyl_y(0,470,4.3,-108.1,-106.9)))
    for k,x in enumerate([-16,16]):add(f'DOWEL_4x12_in_cassette_{k}',cyl_y(x,476,4.,-106,-94))
    return out

def station_meshes():
    result=[];old=REPO/'hardware/gantry_station_v7/02_ALL_INDIVIDUAL_PRINTABLE_STLS'
    for s in ['LEFT','RIGHT']:
        m=trimesh.load_mesh(old/f'TOP_BRIDGE_{s}_HALF.stl');m.apply_translation([0,0,485]);result.append((f'EXISTING_BRIDGE_{s}',m))
    for s,y in [('FRONT',-21.5),('BACK',21.5)]:
        m=trimesh.load_mesh(old/f'CENTRE_SPLICE_PLATE_{s}.stl');m.apply_translation([0,y,485]);result.append((f'EXISTING_SPLICE_{s}',m))
    return result

def no_volume_intersection(a,b,tol=1e-3):
    ba,bb=a.BoundingBox(),b.BoundingBox()
    if any(min(getattr(ba,k+'max'),getattr(bb,k+'max'))-max(getattr(ba,k+'min'),getattr(bb,k+'min'))<=1e-6 for k in 'xyz'):return 0.
    vv=a.intersect(b).Volume();assert vv<tol,vv
    return vv

def build():
    (ROOT/'VALIDATION.json').unlink(missing_ok=True)
    parts,camera,scanner,clearance=create_parts();bolts=hardware();station=station_meshes()
    color={1:(.16,.40,.33),2:(.20,.44,.37),3:(.28,.46,.52),4:(.86,.57,.23),5:(.86,.57,.23),6:(.16,.40,.33)}
    assembly=cq.Assembly(name='SHARED_INSPECTION_HEAD_V2_PROTOTYPE')
    scene=trimesh.Scene();print_parts={};stats={};meshes={}
    def add_scene(name,m,rgb):
        q=m.copy();q.visual.face_colors=[int(c*255) for c in rgb]+[255];q.apply_scale(.001);scene.add_geometry(q,node_name=name)
    for i,(name,s) in parts.items():
        print('Export',i,name,flush=True);assert s.isValid() and len(s.Solids())==1,name
        m=mesh(s);assert m.is_watertight and m.is_winding_consistent and m.volume>0,name
        assert len(m.split(only_watertight=False))==1,name
        p=pose(i,s);print_parts[i]=p;meshes[name]=m
        cq.exporters.export(p,str(PRINT/f'{i:02d}_{name}.stl'),tolerance=.055,angularTolerance=.1)
        cq.exporters.export(s,str(ROOT/'04_SOURCE'/f'{i:02d}_{name}.step'))
        assembly.add(s,name=f'{i:02d}_{name}',color=cq.Color(*color[i]));add_scene(name,m,color[i])
        stats[name]={'valid_BRep':True,'watertight':True,'one_connected_solid':True,'print_dimensions_mm':[round(x,3) for x in v.dims(p)],'volume_mm3':round(m.volume,2),'estimated_solid_PLA_mass_g_at_1p24':round(m.volume*.00124,1)}
    for i,c in enumerate(camera):
        assembly.add(c,name=f'C920_REFERENCE_{i}',color=cq.Color(.08,.09,.1));add_scene(f'C920_REFERENCE_{i}',mesh(c),(.10,.11,.12) if i!=5 else (.27,.35,.40))
    assembly.add(scanner,name='SCANNER_CONSERVATIVE_ENVELOPE_NOT_OEM_CAD',color=cq.Color(.32,.35,.39))
    add_scene('SCANNER_ENVELOPE_NOT_OEM_CAD',mesh(scanner),(.32,.35,.39))
    for n,m in station:add_scene(n,m,(.66,.69,.69))
    pair=[]
    for (i,(na,a)),(j,(nb,b)) in itertools.combinations(parts.items(),2):
        try:vol=no_volume_intersection(a,b)
        except AssertionError as e:raise AssertionError(('printed parts',na,nb,e))
        pair.append({'parts':[i,j],'intersection_mm3':round(vol,7)})
    instruments=[]
    for i,(name,p) in parts.items():
        for obj,shapes in [('camera',camera),('scanner',[scanner])]:
            for s in shapes:
                try:no_volume_intersection(p,s)
                except AssertionError as e:raise AssertionError((name,obj,e))
            instruments.append({'part':i,'instrument':obj,'clear':True})
    hwchecks=[]
    for n,b in bolts.items():
        for i,(name,s) in parts.items():
            try:no_volume_intersection(b,s)
            except AssertionError as e:raise AssertionError(('hardware',n,name,e))
        for s in camera+[scanner]:
            try:no_volume_intersection(b,s)
            except AssertionError as e:raise AssertionError(('hardware/instrument',n,e))
        hwchecks.append(n);assembly.add(b,name='HARDWARE_'+n,color=cq.Color(.63,.66,.67));add_scene('HARDWARE_'+n,mesh(b),(.63,.66,.67))
    bridgechecks=[]
    for name,m in meshes.items():
        for sn,sm in station:
            ext=np.minimum(m.bounds[1],sm.bounds[1])-np.maximum(m.bounds[0],sm.bounds[0])
            if np.any(ext<=1e-5):vol=0.
            else:vol=abs(trimesh.boolean.intersection([m,sm],engine='manifold').volume)
            assert vol<.02,(name,sn,vol);bridgechecks.append({'part':name,'station':sn,'intersection_mm3':round(vol,7)})
    adjustments=[]
    for dy,dz in itertools.product([-22,0,22],HEIGHTS):
        moving=[parts[3][1].translate((0,dy,0)),parts[4][1].translate((0,dy,dz)),parts[5][1].translate((0,dy,dz))]
        for qi,q in enumerate(moving+[c.translate((0,dy,dz)) for c in camera]):
            for j in [1,2,6]:
                try:no_volume_intersection(q,parts[j][1])
                except AssertionError as e:raise AssertionError(('adjustment',dy,dz,qi,j,e))
            no_volume_intersection(q,scanner)
        for q in moving[1:]:no_volume_intersection(q,moving[0])
        adjustments.append({'fore_aft_mm':dy,'height_mm':dz,'clear':True})
    # A conservative optical keep-out, including emitter and receiver paths.
    # Wide in X and Y; starts below the OEM mechanical zero plane. Anything in
    # this prism would need more detailed ray tracing, even if it missed the line.
    optical=box(-15,15,50,210,470,495)
    for name,s in parts.values():no_volume_intersection(s,optical)
    # Test the ability to pull the cassette forward far enough to clear both pins.
    for d in [0,3,6,15]:
        q=parts[4][1].translate((0,-d,0));no_volume_intersection(q,parts[3][1])
    layouts=[('A_SHARED_BASE_S5',[print_parts[1]],[330,240,300]),
             ('B_SCANNER_AND_KEEPER_UM3',[print_parts[6],print_parts[2].translate((0,116,0))],[215,215,200]),
             ('C_CAMERA_UM3',[print_parts[3],print_parts[4].translate((0,54,0)),print_parts[5].translate((0,108,0))],[215,215,200])]
    plate_stats=[]
    for n,seq,bed in layouts:
        c=cq.Compound.makeCompound(seq);size=v.dims(c)
        assert size[0]+10<=bed[0] and size[1]+10<=bed[1] and size[2]<=bed[2],(n,size,bed)
        for a,b in itertools.combinations(seq,2):no_volume_intersection(a,b)
        cq.exporters.export(c,str(PRINT/f'PRINT_PLATE_{n}.stl'),tolerance=.055,angularTolerance=.1)
        plate_stats.append({'name':n,'occupied_dimensions_mm':[round(x,3) for x in size],'with_5mm_brim_mm':[round(size[0]+10,3),round(size[1]+10,3),round(size[2],3)],'nominal_bed_mm':bed})
    # Reuse the exact unchanged camera fit coupons. New scanner template is thin
    # and unambiguously kept outside the assembly print folder.
    for src in (V1/'02_FIT_CHECK').glob('*.stl'):(FIT/src.name).write_bytes(src.read_bytes())
    coupon=box(0,170,0,73,0,2)
    for s,h in OEM:coupon=coupon.cut(cyl_z(s,h,4.6,-1,3))
    cq.exporters.export(coupon,str(FIT/'SCANNER_LONG_SIDE_PATTERN_ONLY_NO_LOAD.stl'))
    cq.exporters.export(scanner,str(REF/'SCANNER_ENVELOPE_NOT_OEM_CAD.step'))
    assembly.save(str(REF/'SHARED_HEAD_ASSEMBLY_NOT_FOR_PRINT.step'),'STEP')
    (REF/'SHARED_HEAD_ASSEMBLY.glb').write_bytes(scene.export(file_type='glb'))
    report={'date':'2026-11-30','status':'digital geometry passed; PLA structural prototype, no physical load rating',
      'required_printed_objects':6,'camera_only_v1_printed_objects':8,
      'parts':stats,'printed_part_intersections':pair,'instrument_checks':instruments,'nominal_hardware_checked':hwchecks,
      'bridge_mesh_checks':bridgechecks,'camera_adjustment_checks':adjustments,'print_plates':plate_stats,
      'camera_front_glass_world_mm':CAMERA_DATUM.tolist(),'scanner_measurement_zero_world_z_mm':SCANNER_Z0,
      'scanner_laser_line_world_y_mm':55.,'scanner_to_15mm_pad_mm':400.,'camera_to_laser_line_y_mm':184.,
      'scanner_OEM_broad_side_holes_sh_mm':OEM,'scanner_thread_engagement_nominal_mm':4.,'scanner_blind_hole_depth_mm':5.,
      'optical_keepout_prism_mm':{'x':[-15,15],'y':[50,210],'z':[470,495]},
      'removal_clearance_camera_forward_mm':15.,'assumptions':{'scanner_envelope':'69 across X x 170 along Y x 73 high Z, conservative box, not detailed OEM CAD','scanner_mass_kg':.85,'material_density_kg_per_mm3':1.24e-6},
      'not_performed':['slicing','physical fit','static dummy-load test','creep test','vibration measurement','whole-frame FEA','real scanner mounting']}
    (ROOT/'VALIDATION.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({'status':report['status'],'parts':6,'plates':plate_stats}),flush=True)

if __name__=='__main__':build()
