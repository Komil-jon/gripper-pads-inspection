"""C920 removable gantry mount. CadQuery millimetres; no camera disassembly.

Run with Python 3.12+, cadquery 2.8, trimesh 5, manifold3d 3.5 and scipy.
The camera model is a community reference, not an OEM tolerance drawing.
"""
from pathlib import Path
import hashlib, importlib, itertools, json, math, os, sys
# OCP needs VTK's type registration, not vtk.py's omnibus movie/HDF import.
sys.modules.setdefault('vtk', importlib.import_module('vtkmodules'))
import cadquery as cq
import numpy as np
import trimesh
from shapely.geometry import Polygon
from shapely.ops import unary_union

ROOT=Path(__file__).resolve().parents[1]
REPO=ROOT.parents[1]
P=json.loads((Path(__file__).with_name('parameters.json')).read_text())
PRINT=ROOT/'01_PRINT'; REF=ROOT/'03_REFERENCE'; FIT=ROOT/'02_FIT_CHECK'
for folder in [PRINT,REF,FIT]: folder.mkdir(exist_ok=True)

def box(x0,x1,y0,y1,z0,z1):
    return cq.Solid.makeBox(x1-x0,y1-y0,z1-z0,cq.Vector(x0,y0,z0))

def cyl_z(x,y,d,z0,z1):
    return cq.Solid.makeCylinder(d/2,z1-z0,cq.Vector(x,y,z0),cq.Vector(0,0,1))

def cyl_y(x,z,d,y0,y1):
    return cq.Solid.makeCylinder(d/2,y1-y0,cq.Vector(x,y0,z),cq.Vector(0,1,0))

def hex_z(x,y,af,z0,z1):
    return cq.Workplane('XY').polygon(6,af/math.cos(math.pi/6)).extrude(z1-z0).val().translate((x,y,z0))

def hex_y(x,z,af,y0,y1):
    return hex_z(0,0,af,0,y1-y0).rotate((0,0,0),(1,0,0),-90).translate((x,y0,z))

def slot_y(x,z,length,width,y0,y1,horizontal=False):
    t=(length-width)/2
    if horizontal:
        return cyl_y(x-t,z,width,y0,y1).fuse(cyl_y(x+t,z,width,y0,y1),box(x-t,x+t,y0,y1,z-width/2,z+width/2)).clean()
    return cyl_y(x,z-t,width,y0,y1).fuse(cyl_y(x,z+t,width,y0,y1),box(x-width/2,x+width/2,y0,y1,z-t,z+t)).clean()

def slot_z(x,y,length,width,z0,z1):
    t=(length-width)/2
    return cyl_z(x,y-t,width,z0,z1).fuse(cyl_z(x,y+t,width,z0,z1),box(x-width/2,x+width/2,y-t,y+t,z0,z1)).clean()

def rounded(x0,x1,y0,y1,z0,z1,r=3):
    q=cq.Workplane('XY').box(x1-x0,y1-y0,z1-z0).edges('|Z').fillet(r).val()
    return q.translate(((x0+x1)/2,(y0+y1)/2,(z0+z1)/2))

def bounds(s):
    b=s.BoundingBox()
    return [b.xmin,b.ymin,b.zmin,b.xmax,b.ymax,b.zmax]

def dims(s):
    b=s.BoundingBox(); return [b.xlen,b.ylen,b.zlen]

def as_mesh(s):
    v,f=s.tessellate(0.055,0.10)
    m=trimesh.Trimesh(vertices=np.array([q.toTuple() for q in v]),faces=np.asarray(f),process=True)
    m.merge_vertices(digits_vertex=6)
    return m

def write(s,path):
    assert s.isValid() and len(s.Solids())==1,(path.name,'invalid or disconnected BRep')
    cq.exporters.export(s,str(path),tolerance=0.055,angularTolerance=0.10)

def normalise(s):
    b=s.BoundingBox(); return s.translate((-b.xmin,-b.ymin,-b.zmin))

def printable_pose(i,s):
    # Bed faces chosen separately from assembled positions.
    if i in [1,4,6]: s=s.rotate((0,0,0),(1,0,0),180)
    elif i in [5,7]: s=s.rotate((0,0,0),(1,0,0),-90)
    return normalise(s)

def camera_shapes():
    src=cq.importers.importStep(str(ROOT/'05_CAMERA_REFERENCE/logitech-c920.step')).solids().vals()
    assert len(src)==7
    # Independently check which solid is the camera housing, not the folding arm.
    matches=[s for s in src if abs(s.BoundingBox().xlen-93.98656)<0.05 and abs(s.BoundingBox().ylen-24)<0.05]
    assert len(matches)==1
    body=matches[0]
    xyz=P['camera_model_front_glass_datum_source_mm']
    def turn(s): return s.translate(tuple(-v for v in xyz)).rotate((0,0,0),(1,0,0),90)
    return [turn(s) for s in src],turn(body)

def make_parts():
    cam,head=camera_shapes()
    # The camera housing's full projected outline is more robust than offsetting
    # its tiny imported fillets. Retain the real contour, including concavities.
    # A 0.02 mm tessellation + 0.015 mm simplification is buffered by an extra
    # 0.04 mm to keep the 0.40 mm nominal clearance conservative.
    vs,fs=head.tessellate(0.02,0.06)
    vv=np.asarray([v.toTuple() for v in vs])
    triangles=[]
    for f in fs:
        poly=Polygon(vv[np.asarray(f)][:,[0,2]])
        if poly.area>1e-8: triangles.append(poly)
    outline=unary_union(triangles)
    if outline.geom_type=='MultiPolygon': outline=max(outline.geoms,key=lambda q:q.area)
    outline=Polygon(outline.exterior).simplify(0.015,preserve_topology=True)
    outline=outline.buffer(P['housing_clearance_per_surface_mm']+0.04,quad_segs=12)
    b=head.BoundingBox(); clearance=P['housing_clearance_per_surface_mm']
    wire=cq.Wire.makePolygon([cq.Vector(x,b.ymin-clearance,z) for x,z in outline.exterior.coords])
    head_clear=cq.Solid.extrudeLinear(wire,[],cq.Vector(0,b.ylen+2*clearance,0)).clean()
    assert head_clear.isValid() and len(head_clear.Solids())==1
    # 1: wide bridge clamp with an adjustable forward arm.
    cap=rounded(-52,52,-42,42,515,523).fuse(rounded(-42,42,-103,-30,515,523)).clean()
    for x in [-44,44]:
        for y in [-34,34]: cap=cap.cut(cyl_z(x,y,5.6,514,524))
    for x in [-27,27]: cap=cap.cut(slot_z(x,-69,50,5.6,514,524))
    for x in [-34,34]: cap=cap.cut(slot_z(x,-94,10,3.6,514,524))
    cap=cap.cut(cyl_z(0,30,4,514,524)).clean()
    # 2 and 3: original bridge/splice stack is 30 mm; central beam is 18 mm.
    lower=rounded(-52,52,-42,42,477,485)
    for x in [-44,44]:
        for y in [-34,34]: lower=lower.cut(cyl_z(x,y,5.6,476,486))
    lower=lower.clean()
    shim=rounded(-18.4,18.4,-18.4,18.4,503,515,1)
    # 4: separate L hanger. Fore/aft flange holes slide in part 1.
    hanger=box(-40,40,-91,-55,507,515).fuse(box(-40,40,-91,-83,440,515))
    # Two gussets leave access to both M5 nuts and the central quick-release nut.
    for x0 in [-40,35]:
        tri=cq.Wire.makePolygon([cq.Vector(x0,-83,442),cq.Vector(x0,-83,507),cq.Vector(x0,-55,507),cq.Vector(x0,-83,442)])
        hanger=hanger.fuse(cq.Solid.extrudeLinear(tri,[],cq.Vector(5,0,0)))
    for x in [-27,27]: hanger=hanger.cut(cyl_z(x,-69,5.6,506,516))
    for x in [-29,29]: hanger=hanger.cut(slot_y(x,470,46,5.6,-92,-82))
    # Open-bottom access window for the M4 nut/bolt throughout the height travel.
    hanger=hanger.cut(slot_y(0,466,64,14,-92,-82)).clean()
    # 5: height receiver. Pins remain fixed here when camera is removed.
    receiver=box(-38,38,-99,-91,442,488)
    for x in [-29,29]: receiver=receiver.cut(cyl_y(x,470,5.6,-100,-90))
    for x in [-16,16]: receiver=receiver.cut(cyl_y(x,476,P['receiver_dowel_bore_mm'],-99.1,-91.8))
    receiver=receiver.cut(cyl_y(0,470,4.5,-100,-90)).cut(hex_y(0,470,7.3,-94.4,-90.9)).clean()
    # 6: rear cradle, contoured from the real community C920 housing BRep.
    rear=rounded(-62,62,-20,22,12,30,3).cut(head_clear)
    rear=rear.cut(box(-26,26,-40,-6,11,75)) # keep the original clip attached and folded
    for x in [-55,55]:
        rear=rear.cut(cyl_z(x,0,3.4,11,31)).cut(hex_z(x,0,5.8,27,31))
    # Two captive nuts can be dropped in from the back before fitting the camera.
    for x in [-18,18]:
        rear=rear.cut(cyl_y(x,22,3.4,16,23))
        rear=rear.cut(box(x-2.95,x+2.95,18,21.1,18.6,31))
    for x in [-36,36]:
        rear=rear.cut(box(x-5,x+5,-18.6,-15.4,11,31)) # 6–8 mm soft clip-parking strap
    rear=rear.cut(box(-5.2,5.2,19.8,23,18.8,25.2)).clean()
    # 7: independent quick plate prints flat and keys into the cradle.
    quick=rounded(-23,23,22,30,14,56,1.5)
    quick=quick.fuse(box(-5,5,20,23,19,25))
    for x in [-18,18]:
        quick=quick.cut(cyl_y(x,22,3.4,19,31)).cut(cyl_y(x,22,6.4,26.6,31))
    quick=quick.cut(cyl_y(-16,46,4.15,19,31))
    quick=quick.cut(slot_y(16,46,5.0,4.15,19,31,horizontal=True))
    quick=quick.cut(cyl_y(0,40,4.5,19,31)).cut(cyl_y(0,51,4.0,19,31)).clean()
    # 8: contoured front keeper, entirely behind the front-glass plane.
    # Its narrower front section retains the housing's wider middle section.
    keeper=rounded(-62,62,-20,22,6,12,3).cut(head_clear)
    keeper=keeper.cut(box(-26,26,-40,-6,5,13))
    for x in [-55,55]: keeper=keeper.cut(cyl_z(x,0,3.4,5,13))
    keeper=keeper.clean()
    lens=tuple(P['nominal_front_glass_position_world_mm'])
    parts={
      1:('UPPER_CLAMP_AND_ARM',cap),2:('UNDERSIDE_KEEPER',lower),3:('CENTRAL_12MM_SHIM',shim),
      4:('FORE_AFT_DROP_HANGER',hanger),5:('HEIGHT_AND_DOWEL_RECEIVER',receiver),
      6:('C920_REAR_BODY_CRADLE',rear.translate(lens)),7:('C920_QUICK_RELEASE_PLATE',quick.translate(lens)),
      8:('C920_FRONT_BODY_KEEPER',keeper.translate(lens)),
    }
    return parts,[s.translate(lens) for s in cam],head,head_clear

def fit_tests(head_clear):
    # These open-sided end coupons check the curved housing without enclosing it.
    coupons=[]
    for sign,name in [(-1,'LEFT'),(1,'RIGHT')]:
        x0,x1=(-55,-35) if sign<0 else (35,55)
        s=box(x0,x1,-17,17,6,25).cut(head_clear).clean()
        # Leave one side of the curved seat open for a nondestructive fit check.
        pose=normalise(s.rotate((0,0,0),(1,0,0),180))
        write(pose,FIT/f'C920_{name}_HOUSING_FIT_COUPON.stl'); coupons.append(pose)
    c=box(0,44,0,30,0,5)
    for (x,y,d) in [(7,8,3.9),(17,8,4.0),(27,8,4.1),(37,8,4.2),(7,22,3.4),(20,22,4.5),(34,22,5.6)]: c=c.cut(cyl_z(x,y,d,-1,6))
    write(c.clean(),FIT/'DOWEL_AND_FASTENER_FIT_COUPON.stl')

def reference_hardware():
    """Actual clearance envelopes. Threads are intentionally not modelled."""
    out={}
    def add(n,s): out[n]=s.clean()
    def washer_z(x,y,od,id,z0,z1): return cyl_z(x,y,od,z0,z1).cut(cyl_z(x,y,id,z0-.1,z1+.1))
    def washer_y(x,z,od,id,y0,y1): return cyl_y(x,z,od,y0,y1).cut(cyl_y(x,z,id,y0-.1,y1+.1))
    def nut_z(x,y,af,d,z0,z1): return hex_z(x,y,af,z0,z1).cut(cyl_z(x,y,d,z0-.1,z1+.1))
    def nut_y(x,z,af,d,y0,y1): return hex_y(x,z,af,y0,y1).cut(cyl_y(x,z,d,y0-.1,y1+.1))
    for k,(x,y) in enumerate(itertools.product([-44,44],[-34,34])):
        add(f'M5x55_bridge_{k}',cyl_z(x,y,5,469,524).fuse(hex_z(x,y,8,524,527.5)))
        add(f'M5_bridge_top_washer_{k}',washer_z(x,y,10,5.4,523,524))
        add(f'M5_bridge_bottom_washer_{k}',washer_z(x,y,10,5.4,476,477))
        add(f'M5_bridge_nut_{k}',nut_z(x,y,8,5.15,472,476))
    for k,x in enumerate([-27,27]):
        add(f'M5x25_fore_aft_{k}',cyl_z(x,-69,5,499,524).fuse(hex_z(x,-69,8,524,527.5)))
        add(f'M5_fore_aft_top_washer_{k}',washer_z(x,-69,10,5.4,523,524))
        add(f'M5_fore_aft_bottom_washer_{k}',washer_z(x,-69,10,5.4,506,507))
        add(f'M5_fore_aft_nut_{k}',nut_z(x,-69,8,5.15,502,506))
    for k,x in enumerate([-29,29]):
        add(f'M5x25_height_{k}',cyl_y(x,470,5,-100,-75).fuse(hex_y(x,470,8,-103.5,-100)))
        add(f'M5_height_front_washer_{k}',washer_y(x,470,10,5.4,-100,-99))
        add(f'M5_height_rear_washer_{k}',washer_y(x,470,10,5.4,-83,-82))
        add(f'M5_height_nut_{k}',nut_y(x,470,8,5.15,-82,-78))
    for k,x in enumerate([-55,55]):
        add(f'M3x30_front_keeper_{k}',cyl_z(x,-129,3,435.5,465.5).fuse(cyl_z(x,-129,5.5,432.5,435.5)))
        add(f'M3_front_keeper_washer_{k}',washer_z(x,-129,7,3.3,435.5,436))
        add(f'M3_front_keeper_nut_{k}',nut_z(x,-129,5.5,3.15,457.3,459.7))
    for k,x in enumerate([-18,18]):
        add(f'M3x10_cradle_to_quickplate_{k}',cyl_y(x,452,3,-112.4,-102.4).fuse(cyl_y(x,452,5.5,-102.4,-99.4)))
        n=nut_y(x,452,5.5,3.15,-110.7,-108.3)
        n=n.rotate((x,-110.7,452),(x,-109.7,452),30)
        add(f'M3_cradle_side_loaded_nut_{k}',n)
    add('M4x20_release_thumb_screw_OD14',cyl_y(0,470,4,-108,-88).fuse(cyl_y(0,470,14,-113,-108)))
    add('M4_release_washer',washer_y(0,470,9,4.3,-108,-107))
    add('M4_release_captive_nut',nut_y(0,470,7,4.15,-94.3,-91.1))
    for k,x in enumerate([-16,16]): add(f'STEEL_DOWEL_4x12_{k}',cyl_y(x,476,4,-104,-92))
    return out

def build():
    parts,cameras,head,head_clear=make_parts()
    hardware=reference_hardware()
    meshes={}; validation={}; assembly=cq.Assembly(name='C920_V12_REMOVABLE_MOUNT')
    colors={1:(.18,.36,.44),2:(.18,.36,.44),3:(.68,.70,.70),4:(.25,.45,.53),5:(.68,.70,.70),6:(.87,.58,.22),7:(.87,.58,.22),8:(.87,.58,.22)}
    print_meshes={}; assembled=[]
    for i,(name,s) in parts.items():
        print('Export',i,name,flush=True)
        assert s.isValid() and len(s.Solids())==1,(name,'BRep failed')
        m=as_mesh(s)
        assert m.is_watertight and m.is_winding_consistent and m.volume>0,(name,'mesh failed')
        assert len(m.split(only_watertight=False))==1,(name,'mesh disconnected')
        meshes[name]=m
        pose=printable_pose(i,s); print_meshes[i]=pose
        filename=f'{i:02d}_{name}'
        write(pose,PRINT/(filename+'.stl'))
        cq.exporters.export(s,str(ROOT/'04_SOURCE'/(filename+'.step')))
        assembly.add(s,name=filename,color=cq.Color(*colors[i]))
        validation[name]={'brep_valid':True,'closed_mesh':True,'consistent_winding':True,'connected_components':1,'volume_mm3':round(float(m.volume),3),'assembly_bounds_mm':[round(v,3) for v in bounds(s)],'print_dimensions_mm':[round(v,3) for v in dims(pose)],'triangles':len(m.faces)}
        assembled.append({'name':filename,'path':f'04_SOURCE/{filename}.step','rgba':[int(v*255) for v in colors[i]]+[255]})
    hardware_checks=[]
    for hname,h in hardware.items():
        for i,(pname,part) in parts.items():
            vol=h.intersect(part).Volume()
            assert vol<1e-3,('hardware/plastic interference',hname,pname,vol)
        v=sum(h.intersect(cam).Volume() for cam in cameras)
        assert v<1e-3,('hardware/camera interference',hname,v)
        hardware_checks.append({'hardware':hname,'no_unintended_plastic_or_camera_interference':True})
        assembly.add(h,name='REFERENCE_'+hname,color=cq.Color(.60,.63,.64))
    # Review assembly STEP retains components; printable parts remain separate.
    for j,cam in enumerate(cameras): assembly.add(cam,name=f'C920_REFERENCE_{j+1}',color=cq.Color(.09,.09,.10) if j!=5 else cq.Color(.28,.35,.40))
    assembly.save(str(REF/'C920_MOUNT_ASSEMBLY_NOT_FOR_PRINT.step'),'STEP')
    # Component intersections: tangent mating faces are allowed, penetration is not.
    pair_checks=[]
    for (i,(na,a)),(j,(nb,b)) in itertools.combinations(parts.items(),2):
        vol=a.intersect(b).Volume()
        assert vol<1e-3,(na,nb,vol)
        pair_checks.append({'parts':[i,j],'intersection_mm3':round(vol,7)})
    camera_checks=[]
    for i,(name,part) in parts.items():
        vol=sum(part.intersect(cam).Volume() for cam in cameras)
        assert vol<1e-3,(name,'camera interference',vol)
        camera_checks.append({'part':i,'camera_intersection_mm3':round(vol,7)})
    # Existing printed bridge, in its actual V12 assembly transform.
    context=[]
    V7=REPO/'hardware/gantry_station_v7/02_ALL_INDIVIDUAL_PRINTABLE_STLS'
    for side in ['LEFT','RIGHT']:
        m=trimesh.load_mesh(V7/f'TOP_BRIDGE_{side}_HALF.stl');m.apply_translation([0,0,485]);context.append(('existing_bridge_'+side,m,[164,170,172,255]))
    for side,y in [('FRONT',-21.5),('BACK',21.5)]:
        m=trimesh.load_mesh(V7/f'CENTRE_SPLICE_PLATE_{side}.stl');m.apply_translation([0,y,485]);context.append(('existing_splice_'+side,m,[122,130,134,255]))
    mesh_checks=[]
    for name,m in meshes.items():
        for cname,cm,col in context:
            # AABB rejection avoids unnecessary exact mesh booleans.
            extent=np.minimum(m.bounds[1],cm.bounds[1])-np.maximum(m.bounds[0],cm.bounds[0])
            if np.any(extent<=1e-5): vol=0.
            else: vol=abs(trimesh.boolean.intersection([m,cm],engine='manifold').volume)
            assert vol<0.02,(name,cname,vol)
            mesh_checks.append({'mount':name,'station':cname,'intersection_mm3':round(vol,6)})
    # All new camera-side material is behind the front-glass plane.
    assert min(parts[i][1].BoundingBox().zmin for i in [6,7,8])>=P['nominal_front_glass_position_world_mm'][2]+5.99
    # Motion limits: both independent adjustments are checked at their extremes.
    adjust_checks=[]
    for dy in [-22,0,22]:
      for dz in [-20,0,20]:
        moving=[parts[4][1].translate((0,dy,0)),parts[5][1].translate((0,dy,dz))]+[parts[i][1].translate((0,dy,dz)) for i in [6,7,8]]
        for i,q in enumerate(moving):
          for fixed in [parts[1][1],parts[2][1],parts[3][1]]:
            vol=q.intersect(fixed).Volume(); assert vol<1e-3,('adjustment fixed collision',dy,dz,i,vol)
        # Receiver sliding against hanger and cradle/quick plate against receiver.
        assert moving[0].intersect(moving[1]).Volume()<1e-3
        for cam in cameras:
          v=moving[0].intersect(cam.translate((0,dy,dz))).Volume();assert v<1e-3,('adjusted camera/hanger',dy,dz,v)
        adjust_checks.append({'fore_aft_mm':dy,'height_mm':dz,'passed':True})
    # Three compact multi-body build plates (individual STLs are the same geometry).
    plate1=[print_meshes[1],normalise(print_meshes[2].rotate((0,0,0),(0,0,1),90)).translate((110,0,0))]
    cq.exporters.export(cq.Compound.makeCompound(plate1),str(PRINT/'PRINT_PLATE_A_CLAMP_PARTS_UM3.stl'))
    plate2=[print_meshes[4],print_meshes[5].translate((90,0,0)),print_meshes[3].translate((0,50,0))]
    cq.exporters.export(cq.Compound.makeCompound(plate2),str(PRINT/'PRINT_PLATE_B_ADJUSTMENT_PARTS_UM3.stl'))
    # Third plate keeps all small camera parts together with clearance.
    plate3=[print_meshes[6],print_meshes[8].translate((0,60,0)),print_meshes[7].translate((135,0,0))]
    cq.exporters.export(cq.Compound.makeCompound(plate3),str(PRINT/'PRINT_PLATE_C_CAMERA_PARTS_UM3.stl'))
    plate_sizes=[]
    for label,seq in [('A',plate1),('B',plate2),('C',plate3)]:
        size=dims(cq.Compound.makeCompound(seq));assert size[0]+10<=215 and size[1]+10<=215 and size[2]<=200
        plate_sizes.append({'plate':label,'dimensions_mm':[round(v,3) for v in size],'with_5mm_brim_mm':[round(size[0]+10,3),round(size[1]+10,3),round(size[2],3)],'printer':'UltiMaker 3 nominal 215x215x200; check enabled profile'})
    fit_tests(head_clear)
    # Full assembly glTF uses metres, while all STL/STEP outputs use millimetres.
    scene=trimesh.Scene()
    for name,m in meshes.items():
        i=next(i for i,(n,s) in parts.items() if n==name);m=m.copy();m.visual.face_colors=[int(v*255) for v in colors[i]]+[255];m.apply_scale(.001);scene.add_geometry(m,node_name=name)
    for i,cam in enumerate(cameras):
        m=as_mesh(cam);m.visual.face_colors=[25,27,29,255] if i!=5 else [70,92,105,255];m.apply_scale(.001);scene.add_geometry(m,node_name='C920_reference_'+str(i))
    for name,h in hardware.items():
        m=as_mesh(h);m.visual.face_colors=[155,163,165,255];m.apply_scale(.001);scene.add_geometry(m,node_name='REFERENCE_'+name)
    for name,m,col in context:
        m=m.copy();m.visual.face_colors=col;m.apply_scale(.001);scene.add_geometry(m,node_name=name)
    (REF/'C920_MOUNT_ASSEMBLY.glb').write_bytes(scene.export(file_type='glb'))
    # Small STL stand reference is not duplicated; retain exact paths/transforms.
    (REF/'assembly_manifest.json').write_text(json.dumps({'units':'mm; GLB uses metres','parts':assembled,'station_context':[{'part':n,'rgba':c} for n,m,c in context],'camera_front_glass_position_mm':P['nominal_front_glass_position_world_mm']},indent=2)+'\n')
    report={'status':'digital geometry checks passed; physical first fit not performed','date':'2026-11-30','parameters':P,'parts':validation,'part_intersections':pair_checks,'camera_intersections':camera_checks,'existing_bridge_intersections':mesh_checks,'hardware_clearance_checks':hardware_checks,'independent_adjustment_extremes':adjust_checks,'print_plates':plate_sizes,'source_camera_body_width_mm':head.BoundingBox().xlen,'nominal_camera_to_belt_mm':P['nominal_front_glass_position_world_mm'][2]-P['belt_top_world_mm'],'physical_tests':{'camera_fit':'not performed','bridge_fit':'not performed','clamping_and_remount_repeatability':'not performed','Cura_slicing':'not performed'}}
    (ROOT/'VALIDATION.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({'status':report['status'],'parts':len(parts),'camera_solids':len(cameras),'plates':plate_sizes}),flush=True)

if __name__=='__main__': build()
