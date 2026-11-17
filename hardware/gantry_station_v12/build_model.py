"""V12 mesh builder; Python + numpy + Shapely >=2.1 + matplotlib. Units mm.
Exact planar surfaces and 96-sided bores, no voxels. See model.scad for editable CAD.
"""
from pathlib import Path
import json, struct
from collections import Counter, defaultdict
import numpy as np
from shapely.geometry import box, Point, Polygon
from shapely.ops import unary_union
from shapely.geometry.polygon import orient
from shapely import constrained_delaunay_triangles
ROOT=Path(__file__).resolve().parent
V7=ROOT.parent/'gantry_station_v7'
PIN_DIAMETER=4.4
Z=[0,3.8,22.2,30,40,140,160,260,278,290]

def polygons(s):
    if s.is_empty:return []
    return [s] if isinstance(s,Polygon) else [p for p in s.geoms if isinstance(p,Polygon)]

def loops(s):
    result=[]
    for p in polygons(s):
        p=orient(p,sign=1)
        result.extend([list(p.exterior.coords)[:-1]]+[list(r.coords)[:-1] for r in p.interiors])
    return result

def profile(z):
    outer=box(-70,-46,24,46)
    if z<30 or z>=278:body=outer
    else:
        corners=unary_union([box(a,y0,b,y1) for a,b in [(-70,-40),(-6,24)] for y0,y1 in [(-46,-22),(22,46)]])
        body=corners if 40<z<140 or 160<z<260 else unary_union([corners,outer.difference(box(-56,-32,10,32))])
    for x in [-50,0]:
        for y in [-29,29]:body=body.difference(Point(x,y).buffer(2.9,quad_segs=24))
    if 3.8<z<22.2:
        for y in [-30,30]:body=body.difference(box(10,y-10.2,26,y+10.2))
    return body

def split_segment(a,b,points):
    a=np.array(a); b=np.array(b); d=b-a; length2=float(d@d); ts=[0.,1.]
    for p in points:
        p=np.array(p); t=float((p-a)@d/length2)
        if 1e-8<t<1-1e-8 and np.linalg.norm(a+t*d-p)<1e-7:ts.append(t)
    return [tuple(a+t*d) for t in sorted(set(round(t,10) for t in ts))]

def cap(shape,points,z,up):
    triangles=[]
    for poly in polygons(shape):
        rings=[]
        for ring in [poly.exterior,*poly.interiors]:
            coords=list(ring.coords); verts=[]
            for a,b in zip(coords[:-1],coords[1:]):verts.extend(split_segment(a,b,points)[:-1])
            rings.append(verts)
        for t in constrained_delaunay_triangles(Polygon(rings[0],rings[1:])).geoms:
            a=np.array(list(orient(t,sign=1).exterior.coords)[:3]); xyz=np.column_stack([a,np.full(3,z)])
            triangles.append(xyz if up else xyz[::-1])
    return triangles

def mesh(height=290):
    zs=[v for v in Z if v<height]+[height]
    profiles=[profile((a+b)/2) for a,b in zip(zs[:-1],zs[1:])]
    empty=Polygon(); pp=[]
    for i,z in enumerate(zs):
        prev=profiles[i-1] if i else empty; nxt=profiles[i] if i<len(profiles) else empty
        pp.append(set(tuple(v) for s in [prev,nxt,prev.difference(nxt),nxt.difference(prev)] for l in loops(s) for v in l))
    tri=[]
    for i,(z0,z1) in enumerate(zip(zs[:-1],zs[1:])):
        for ring in loops(profiles[i]):
            for a,b in zip(ring,ring[1:]+ring[:1]):
                lower=split_segment(a,b,pp[i]); upper=split_segment(a,b,pp[i+1])
                wall=[(*p,z0) for p in lower]+[(*p,z1) for p in upper[::-1]]; centre=np.mean(wall,axis=0)
                for p,q in zip(wall,wall[1:]+wall[:1]):
                    if np.linalg.norm(np.cross(np.array(p)-centre,np.array(q)-centre))>1e-9:tri.append(np.array([centre,p,q]))
    for i,z in enumerate(zs):
        prev=profiles[i-1] if i else empty; nxt=profiles[i] if i<len(profiles) else empty
        tri+=cap(prev.difference(nxt),pp[i],z,True); tri+=cap(nxt.difference(prev),pp[i],z,False)
    return circular_pin_bore(np.array(tri))

def circular_pin_bore(tri):
    """Subtract the Y-axis round bore from the three solid socket-wall spans.

    All affected end faces are planar XZ faces. Retriangulate those faces with
    the circular opening, preserving their outer boundary vertices, then add
    the inward-facing cylinder surface. This avoids stepped Z approximations.
    """
    circle=orient(Point(20,13).buffer(PIN_DIAMETER/2,quad_segs=24),sign=1)
    keep=np.ones(len(tri),dtype=bool); added=[]
    planes=[(-46,-1),(-40.2,1),(-19.8,-1),(19.8,1),(40.2,-1),(46,1)]
    for y,normal in planes:
        mask=np.all(np.isclose(tri[:,:,1],y,atol=1e-7,rtol=0),axis=1)
        assert mask.any(),y
        projected=np.round(tri[mask][:,:,[0,2]],9)
        face=unary_union([Polygon(t) for t in projected])
        assert face.covers(circle),(y,'bore must be wholly inside wall face')
        points=set(tuple(v) for t in projected for v in t)
        points.update(list(circle.exterior.coords)[:-1])
        new=cap(face.difference(circle),points,y,normal<0)
        added.extend(t[:,[0,2,1]] for t in new)
        keep[mask]=False
    ring=list(circle.exterior.coords)[:-1]
    for y0,y1 in [(-46,-40.2),(-19.8,19.8),(40.2,46)]:
        for a,b in zip(ring,ring[1:]+ring[:1]):
            p=np.array([(a[0],y0,a[1]),(b[0],y0,b[1]),(b[0],y1,b[1]),(a[0],y1,a[1])])
            added.extend([p[[0,1,2]],p[[0,2,3]]])
    return np.concatenate([tri[keep],np.array(added)])

def write_stl(tri,path):
    path.parent.mkdir(parents=True,exist_ok=True); rows=[]
    for t in tri.astype(np.float32):
        n=np.cross(t[1]-t[0],t[2]-t[0]); n/=np.linalg.norm(n)
        rows.append(struct.pack('<12fH',*n,*t[0],*t[1],*t[2],0))
    path.write_bytes(b'V12 one-piece lower stand; millimetres'.ljust(80,b'\0')+struct.pack('<I',len(rows))+b''.join(rows))

def read_stl(path):
    b=path.read_bytes()
    return np.frombuffer(b,dtype=np.dtype([('n','<f4',3),('v','<f4',(3,3)),('a','<u2')]),offset=84)['v'].copy()

def validate(tri,expected_components=1):
    verts={}; faces=[]
    for row in tri.astype(np.float32):
        f=[]
        for v in row:
            k=tuple(float(x) for x in v)
            if k not in verts:verts[k]=len(verts)
            f.append(verts[k])
        faces.append(f)
    edges=Counter(); oriented=Counter(); adj=defaultdict(set)
    for f in faces:
        assert len(set(f))==3
        for a,b in zip(f,f[1:]+f[:1]):
            edges[tuple(sorted([a,b]))]+=1; oriented[a,b]+=1; adj[a].add(b); adj[b].add(a)
    bad=sum(v!=2 for v in edges.values()); winding=sum(oriented[a,b]!=oriented[b,a] for a,b in edges)
    todo=set(verts.values()); components=0
    while todo:
        components+=1; stack=[todo.pop()]
        while stack:
            for v in adj[stack.pop()]:
                if v in todo:todo.remove(v); stack.append(v)
    volume=np.einsum('ij,ij->i',tri[:,0],np.cross(tri[:,1],tri[:,2])).sum()/6
    r=dict(watertight=bad==0,nonmanifold_edges=bad,winding_errors=winding,components=components,volume_mm3=round(float(volume),2),dimensions_mm=np.ptp(tri.reshape(-1,3),axis=0).round(4).tolist(),triangles=len(tri))
    assert bad==0 and winding==0 and components==expected_components and volume>0,r
    return r

def print_plate(left,right):
    """Two separate upright parts, 20 mm apart, centred for an S5 build plate."""
    layout=[]
    for tri,cx in [(left,-57),(right,57)]:
        part=tri.copy()
        bounds=part.reshape(-1,3)
        part[:,:,0]+=cx-(bounds[:,0].min()+bounds[:,0].max())/2
        part[:,:,1]-=(bounds[:,1].min()+bounds[:,1].max())/2
        part[:,:,2]-=bounds[:,2].min()
        assert np.isclose(part[:,:,2].min(),0)
        layout.append(part)
    gap=float(layout[1][:,:,0].min()-layout[0][:,:,0].max())
    assert np.isclose(gap,20)
    target=ROOT/'01_PRINT'/'PRINT_BOTH_BOTTOMS_UPRIGHT_S5_ROUND_HOLES.stl'
    write_stl(np.concatenate(layout),target)
    result=validate(read_stl(target),expected_components=2)
    assert result['dimensions_mm']==[208.,92.,290.]
    result.update(part_gap_mm=gap,orientation='upright, flat bases at Z=0',
                  assumed_printer='UltiMaker S5',brim_width_mm=8,
                  envelope_with_8mm_brim_mm=[224,108,290],
                  print_sequence='All at once',cura_slicing='Not performed')
    assert all(a<=b for a,b in zip(result['envelope_with_8mm_brim_mm'],[330,240,300]))
    return result

def validate_pin_bore(tri,side):
    """Check circular openings on both outside faces and all four socket walls."""
    x=20 if side=='LEFT' else -20
    for y in [-46,-40.2,-19.8,19.8,40.2,46]:
        flat=tri[np.all(np.isclose(tri[:,:,1],y,atol=1e-5,rtol=0),axis=1)]
        face=unary_union([Polygon(t[:,[0,2]]) for t in flat])
        holes=[Polygon(r) for p in polygons(face) for r in p.interiors]
        matched=[h for h in holes if h.centroid.distance(Point(x,13))<1e-4]
        assert len(matched)==1,(side,y,'missing round pin opening')
        coords=np.array(matched[0].exterior.coords)[:-1]
        assert len(coords)==96,(side,y,len(coords))
        radii=np.linalg.norm(coords-np.array([x,13]),axis=1)
        assert np.max(np.abs(radii-PIN_DIAMETER/2))<2e-5,(side,y,radii)
        assert np.allclose(np.ptp(coords,axis=0),[PIN_DIAMETER]*2,atol=2e-5)
    return dict(circular_openings_checked=6,segments_per_opening=96,
                diameter_mm=PIN_DIAMETER,centre_xz_mm=[x,13])

def render(parts,path,elev=19,azim=-63,limits=None):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection
    fig=plt.figure(figsize=(9,9),facecolor='#fafaf8'); ax=fig.add_subplot(111,projection='3d',computed_zorder=False); ax.set_facecolor('#fafaf8')
    triangles=np.concatenate([t for t,c in parts])
    colours=np.concatenate([np.tile(matplotlib.colors.to_rgba(c),(len(t),1)) for t,c in parts])
    ax.add_collection3d(Poly3DCollection(triangles,facecolors=colours,linewidths=0,shade=True,lightsource=matplotlib.colors.LightSource(azdeg=305,altdeg=35)))
    if limits is None:limits=[(-230,230),(-90,90),(0,540)]
    ax.set(xlim=limits[0],ylim=limits[1],zlim=limits[2]); ax.set_box_aspect([b-a for a,b in limits]); ax.view_init(elev,azim); ax.set_proj_type('ortho'); ax.set_axis_off(); fig.subplots_adjust(0,0,1,1)
    path.parent.mkdir(parents=True,exist_ok=True); fig.savefig(path,dpi=190,facecolor=fig.get_facecolor()); plt.close(fig)

def main():
    left=mesh(); right=left.copy(); right[:,:,0]*=-1; right=right[:,::-1,:]; results={}
    for side,tri in [('LEFT',left),('RIGHT',right)]:
        p=ROOT/'01_PRINT'/f'{side}_ONE_PIECE_BOTTOM_94x92x290mm.stl'; write_stl(tri,p); results[side]=validate(read_stl(p)); assert results[side]['dimensions_mm']==[94.,92.,290.]
        results[side]['pin_bore']=validate_pin_bore(read_stl(p),side)
        coupon=mesh(30)
        if side=='RIGHT':coupon[:,:,0]*=-1; coupon=coupon[:,::-1,:]
        p=ROOT/'02_FIT_CHECK'/f'{side}_SOCKET_AND_BOLT_FIT_COUPON_30mm.stl'; write_stl(coupon,p); results[side+'_coupon']=validate(read_stl(p))
        results[side+'_coupon']['pin_bore']=validate_pin_bore(read_stl(p),side)
    results['S5_combined_print_plate']=print_plate(left,right)
    for side in ['LEFT','RIGHT']:
        post=read_stl(next(V7.rglob(f'EXISTING_232mm_POST_{side}_UNCHANGED.stl')))
        foot=post[np.max(post[:,:,2],axis=1)<.01]; assert np.allclose(np.ptp(foot.reshape(-1,3),axis=0)[:2],[94,92])
        original_base=unary_union([Polygon(t[:,:2]) for t in foot])
        centres=sorted((round(Polygon(r).centroid.x,4),round(Polygon(r).centroid.y,4)) for r in original_base.interiors)
        expected=sorted((x,y) for x in ([-50,0] if side=='LEFT' else [0,50]) for y in [-29,29])
        assert centres==expected,(side,centres)
        results[side]['original_column_bolt_centres_verified']=True
    parts=[]
    for side,tri,dx in [('LEFT',left,-143),('RIGHT',right,143)]:
        tri=tri.copy(); tri[:,:,0]+=dx; parts.append((tri,'#487e8d'))
        post=read_stl(next(V7.rglob(f'EXISTING_232mm_POST_{side}_UNCHANGED.stl'))); post+=np.array([dx,0,290]); parts.append((post,'#c3c4bf'))
    for name,dy in [('FRONT',3),('BACK',-3)]:
        tri=read_stl(next(V7.rglob(f'BOTTOM_UNDER_BELT_CROSSBAR_{name}_18mm.stl'))); tri[:,:,1]+=dy; parts.append((tri,'#8d938c'))
    for side in ['LEFT','RIGHT']:
        tri=read_stl(next(V7.rglob(f'TOP_BRIDGE_{side}_HALF.stl'))); tri[:,:,2]+=485; parts.append((tri,'#c3c4bf'))
    ref=ROOT/'03_REFERENCE'; write_stl(np.concatenate([t for t,c in parts]),ref/'ASSEMBLY_NOT_FOR_PRINT.stl'); render(parts,ref/'V12_ASSEMBLY.png')
    clipped=[]
    for tri,c in parts:
        keep=(tri[:,:,0].max(1)<-110)&(tri[:,:,2].min(1)<365)&(tri[:,:,2].max(1)>238)
        if keep.any():clipped.append((tri[keep],c))
    render(clipped,ref/'V12_FLUSH_COLUMN_JOINT.png',23,-58,[(-220,-110),(-55,55),(245,350)])
    results['interfaces']=dict(footprint_mm=[94,92],height_mm=290,rod_centres_y_mm=[-30,30],rod_spacing_mm=60,previous_rod_spacing_mm=66,socket_mm=[14,20.4,18.4],circular_pin_bore_diameter_mm=PIN_DIAMETER,pin_bore_segments=96,pin_centre_local_xz_mm=[20,13],M5_clearance_diameter_mm=5.8,left_bolt_centres_xy_mm=[[x,y] for x in [-50,0] for y in [-29,29]],right_bolt_centres_xy_mm=[[x,y] for x in [0,50] for y in [-29,29]],actual_rod_engagement_mm=11,overall_top_height_mm=528,original_column_footprint_match=True,physical_fit='Not yet checked',load_test='Not performed')
    (ROOT/'VALIDATION.json').write_text(json.dumps(results,indent=2)+'\n'); print(json.dumps(results,indent=2))
if __name__=='__main__':main()
