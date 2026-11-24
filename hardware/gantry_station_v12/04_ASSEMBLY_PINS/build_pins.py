"""Rebuild V12 assembly pins and audit their matching STL holes. Units: mm.

Requires the same Python environment as ../build_model.py. No CAD packages.
Pins are alignment/fit prototypes, not replacements for structural fasteners.
"""
from pathlib import Path
import importlib.util
import hashlib
import json
import csv
import numpy as np
from shapely.geometry import LineString, Polygon, Point
from shapely.ops import unary_union, polygonize

ROOT=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('gantry',ROOT.parent/'build_model.py')
gantry=importlib.util.module_from_spec(spec)
spec.loader.exec_module(gantry)
V7=gantry.V7
N=96

# A's 18 mm larger end goes into the new bottom; the 11.5 mm smaller end
# goes into the original column. No head, foot, or printed retention feature.
TYPES={
 'A_MOUNTS':dict(quantity=8,diameters_mm=[5.4,4.9],length_mm=29.5,
   rings=[(0,2.4),(.3,2.7),(17.75,2.7),(18,2.45),(29.2,2.45),(29.5,2.15)]),
 'B_LOWER_BARS':dict(quantity=4,diameters_mm=[4.0],length_mm=30,
   rings=[(0,1.7),(.3,2),(29.7,2),(30,1.7)]),
 'C_CENTRE_SPLICES':dict(quantity=4,diameters_mm=[5.0],length_mm=52,
   rings=[(0,2.2),(.3,2.5),(51.7,2.5),(52,2.2)]),
 'D_PLATFORM_TO_STANDS':dict(quantity=4,diameters_mm=[5.7],length_mm=62,
   rings=[(0,2.55),(.3,2.85),(61.7,2.85),(62,2.55)]),
 'E_OPTIONAL_SEAM_DOWELS':dict(quantity=2,diameters_mm=[3.9],length_mm=24,
   rings=[(0,1.65),(.3,1.95),(23.7,1.95),(24,1.65)])}


def pin(rings):
    angles=np.arange(N)*2*np.pi/N
    layers=[np.column_stack([r*np.cos(angles),r*np.sin(angles),np.full(N,z)]) for z,r in rings]
    triangles=[]
    for a,b in zip(layers[:-1],layers[1:]):
        for i in range(N):
            j=(i+1)%N
            triangles.extend([[a[i],a[j],b[j]],[a[i],b[j],b[i]]])
    for layer,up in [(layers[0],False),(layers[-1],True)]:
        centre=np.array([0.,0.,layer[0,2]])
        for i in range(N):
            j=(i+1)%N
            triangles.append([centre,layer[i],layer[j]] if up else [centre,layer[j],layer[i]])
    return np.array(triangles)


def section_polygons(tri,axis,position):
    segments=[]
    for face in tri.astype(float):
        pts=[]
        for i,j in [(0,1),(1,2),(2,0)]:
            a,b=face[i],face[j]
            if (a[axis]-position)*(b[axis]-position)<0:
                pts.append(np.delete(a+(b-a)*(position-a[axis])/(b[axis]-a[axis]),axis))
        if len(pts)==2:
            segments.append(LineString(np.round(pts,5)))
    return list(polygonize(unary_union(segments)))


def measure_hole(path,axis,position,centre,diameter):
    tri=gantry.read_stl(path)
    candidates=[]
    for p in section_polygons(tri,axis,position):
        bounds=p.bounds
        if p.centroid.distance(Point(*centre))<.02 and np.allclose(
                [bounds[2]-bounds[0],bounds[3]-bounds[1]],[diameter]*2,atol=.015):
            candidates.append(p)
    assert len(candidates)==1,(str(path),axis,position,centre,[(p.bounds,p.area) for p in candidates])
    p=candidates[0]
    coords=np.array(p.exterior.coords)[:-1]
    # Inradius accounts for polygonal STL facets, rather than just max diameter.
    inradius=p.exterior.distance(Point(*centre))
    return dict(source=str(path.relative_to(ROOT.parents[2])),section_axis='XYZ'[axis],
                section_mm=position,centre_mm=list(centre),nominal_hole_diameter_mm=diameter,
                measured_bounds_mm=[round(x,5) for x in p.bounds],
                inscribed_diameter_mm=round(2*inradius,5))


def source(name):return next(V7.rglob(name))


def audit():
    measurements={}
    # Eight original mounting holes, two different sizes across the mating pair.
    for side in ['LEFT','RIGHT']:
        xs=[-50,0] if side=='LEFT' else [0,50]
        for x in xs:
            for y in [-29,29]:
                measurements[f'A_{side}_column_{x}_{y}']=measure_hole(
                    source(f'EXISTING_232mm_POST_{side}_UNCHANGED.stl'),2,5,(x,y),5.3)
                measurements[f'A_{side}_bottom_{x}_{y}']=measure_hole(
                    ROOT.parent/'01_PRINT'/f'{side}_ONE_PIECE_BOTTOM_94x92x290mm.stl',2,285,(x,y),5.8)
        # Two platform/stand through-pins per side: aligned at global Z499/514.
        for z in [209,224]:
            measurements[f'D_{side}_column_{z}']=measure_hole(
                source(f'EXISTING_232mm_POST_{side}_UNCHANGED.stl'),1,.13,(0,z),6.1)
        for z in [14,29]:
            measurements[f'D_{side}_platform_{z}']=measure_hole(
                source(f'TOP_BRIDGE_{side}_HALF.stl'),1,28,( -143 if side=='LEFT' else 143,z),6.1)
    # New socket bores: two ends of two lower bars, measured on outer faces.
    for side,x in [('LEFT',20),('RIGHT',-20)]:
        path=ROOT.parent/'01_PRINT'/f'{side}_ONE_PIECE_BOTTOM_94x92x290mm.stl'
        for y in [-45,45]:
            measurements[f'B_{side}_socket_{y}']=measure_hole(path,1,y,(x,13),4.4)
    for name,ys in [('FRONT',-33),('BACK',33)]:
        for x in [-123,123]:
            measurements[f'B_{name}_bar_{x}']=measure_hole(
                source(f'BOTTOM_UNDER_BELT_CROSSBAR_{name}_18mm.stl'),1,ys,(x,13),5.4)
    # The four long splice pins run through BOTH side plates and the beam.
    for x in [-62,-35,35,62]:
        side='LEFT' if x<0 else 'RIGHT'
        measurements[f'C_beam_{x}']=measure_hole(source(f'TOP_BRIDGE_{side}_HALF.stl'),1,-18.8,(x,10),5.4)
        for plate in ['FRONT','BACK']:
            measurements[f'C_{plate}_plate_{x}']=measure_hole(source(f'CENTRE_SPLICE_PLATE_{plate}.stl'),1,.1,(x,10),5.5)
    for side,x in [('LEFT',-.1),('RIGHT',.1)]:
        for y in [-10,10]:
            measurements[f'E_{side}_{y}']=measure_hole(source(f'TOP_BRIDGE_{side}_HALF.stl'),0,x,(y,9),4.3)
    # Verify the two blind seam holes stop at 17.5 mm in each half.
    for side,x in [('LEFT',-18),('RIGHT',18)]:
        polys=section_polygons(gantry.read_stl(source(f'TOP_BRIDGE_{side}_HALF.stl')),0,x)
        assert not any(p.centroid.distance(Point(y,9))<.02 and p.area<20 for p in polys for y in [-10,10])
    for key,r in measurements.items():
        diameter=(4.9 if '_column_' in key else 5.4) if key.startswith('A_') else {'B':4.,'C':5.,'D':5.7,'E':3.9}[key[0]]
        assert r['inscribed_diameter_mm']-diameter>.35,(key,r,diameter)
        r['pin_diameter_mm']=diameter
        r['minimum_diametral_clearance_mm']=round(r['inscribed_diameter_mm']-diameter,5)
    return measurements


def orient_pin(tri,axis,origin):
    out=tri.copy()
    if axis=='Y':out=np.stack([tri[:,:,0],tri[:,:,2],-tri[:,:,1]],axis=2)
    if axis=='X':out=np.stack([tri[:,:,2],tri[:,:,1],-tri[:,:,0]],axis=2)
    return out+np.array(origin)


def assembly_reference(models):
    scene=[gantry.read_stl(ROOT.parent/'03_REFERENCE'/'ASSEMBLY_NOT_FOR_PRINT.stl')]
    for name,y in [('FRONT',-21.5),('BACK',21.5)]:
        scene.append(gantry.read_stl(source(f'CENTRE_SPLICE_PLATE_{name}.stl'))+np.array([0,y,485]))
    for origin,xs in [(-143,[-50,0]),(143,[0,50])]:
        for x in xs:
            for y in [-29,29]:scene.append(orient_pin(models['A_MOUNTS'],'Z',[origin+x,y,272]))
    for x in [-123,123]:
        scene.append(orient_pin(models['B_LOWER_BARS'],'Y',[x,-47,13]))
        # Reverse the rear pin so its outside end also protrudes by one mm.
        rear=orient_pin(models['B_LOWER_BARS'],'Y',[x,-47,13]);rear[:,:,1]*=-1
        scene.append(rear[:,::-1,:])
    for x in [-62,-35,35,62]:scene.append(orient_pin(models['C_CENTRE_SPLICES'],'Y',[x,-26,495]))
    for x in [-143,143]:
        for z in [499,514]:scene.append(orient_pin(models['D_PLATFORM_TO_STANDS'],'Y',[x,-31,z]))
    for y in [-10,10]:scene.append(orient_pin(models['E_OPTIONAL_SEAM_DOWELS'],'X',[-12,y,494]))
    gantry.write_stl(np.concatenate(scene),ROOT/'REFERENCE_FRAME_WITH_PINS_NOT_FOR_PRINT.stl')


def layout_diagram(rows):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig,ax=plt.subplots(figsize=(8,7))
    colours={'A':'#3d7894','B':'#63945d','C':'#bd8645','D':'#8c619d'}
    for name,x,y,d in rows:
        ax.add_patch(plt.Circle((x,y),d/2,color=colours[name[0]]))
    for label,y,text in [('A',0,'A: 8 stepped mount pins (two rows)'),('B',30,'B: 4 lower-bar pins'),('C',48,'C: 4 centre-splice pins'),('D',66,'D: 4 platform-to-stand pins')]:
        ax.text(44,y,text,va='center',fontsize=11,color=colours[label])
    ax.set_aspect('equal');ax.set_xlim(-8,130);ax.set_ylim(78,-10)
    ax.axis('off');ax.set_title('20-pin print layout — top view\nPins upright; no attached feet or heads',fontsize=14)
    fig.tight_layout();fig.savefig(ROOT/'PRINT_LAYOUT.png',dpi=170);plt.close(fig)


def main():
    ROOT.mkdir(exist_ok=True)
    results={'hole_audit':audit(),'parts':{},'validation_status':'digital geometry only; physical fit/load untested'}
    models={};layouts=[];rows=[];inventory=[]
    for name,info in TYPES.items():
        tri=pin(info['rings']);models[name]=tri
        single=ROOT/'INDIVIDUAL'/f'{name}_ONE_PIN.stl';gantry.write_stl(tri,single)
        result=gantry.validate(gantry.read_stl(single));result.update(info)
        results['parts'][name]=result
        for number in range(info['quantity']):
            if name.startswith('E'):continue
            if name.startswith('A'):x=(number%4)*12;y=(number//4)*12
            else:x=number*12;y={'B':30,'C':48,'D':66}[name[0]]
            layouts.append(tri+np.array([x,y,0]));rows.append((name,x,y,max(info['diameters_mm'])))
        inventory.append(dict(group=name,quantity=info['quantity'],diameter_mm='/'.join(str(d) for d in info['diameters_mm']),length_mm=info['length_mm'],included_in_main_20=not name.startswith('E')))
    target=ROOT/'PRINT_20_CONNECTING_PINS_UPRIGHT.stl';gantry.write_stl(np.concatenate(layouts),target)
    results['main_print_plate']=gantry.validate(gantry.read_stl(target),expected_components=20)
    assert results['main_print_plate']['dimensions_mm'][2]==62
    gantry.write_stl(np.concatenate([models['E_OPTIONAL_SEAM_DOWELS']+np.array([i*12,0,0]) for i in range(2)]),ROOT/'OPTIONAL_2_CENTRE_SEAM_DOWELS_D3p9x24.stl')
    results['optional_seam_plate']=gantry.validate(gantry.read_stl(ROOT/'OPTIONAL_2_CENTRE_SEAM_DOWELS_D3p9x24.stl'),expected_components=2)
    tests=[models[name]+np.array([i*12,0,0]) for i,name in enumerate(TYPES)]
    gantry.write_stl(np.concatenate(tests),ROOT/'TEST_FIRST_ONE_OF_EACH_5_PINS.stl')
    results['test_plate']=gantry.validate(gantry.read_stl(ROOT/'TEST_FIRST_ONE_OF_EACH_5_PINS.stl'),expected_components=5)
    with (ROOT/'PIN_INVENTORY.csv').open('w',newline='') as stream:
        writer=csv.DictWriter(stream,fieldnames=list(inventory[0]));writer.writeheader();writer.writerows(inventory)
    sources={r['source'] for r in results['hole_audit'].values()}
    results['source_sha256']={s:hashlib.sha256((ROOT.parents[2]/s).read_bytes()).hexdigest() for s in sorted(sources)}
    assembly_reference(models);layout_diagram(rows)
    (ROOT/'VALIDATION.json').write_text(json.dumps(results,indent=2)+'\n')
    print(json.dumps({'hole_sections_checked':len(results['hole_audit']),'print_plate':results['main_print_plate'],'groups':inventory},indent=2))


if __name__=='__main__':main()
