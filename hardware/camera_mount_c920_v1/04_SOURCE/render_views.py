"""Render the actual exported CAD mesh, including its original camera reference."""
from pathlib import Path
import numpy as np
import trimesh
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
from mpl_toolkits.mplot3d import proj3d

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / '03_REFERENCE'
scene = trimesh.load(OUT / 'C920_MOUNT_ASSEMBLY.glb', force='scene')
items = {}
for name in scene.graph.nodes_geometry:
    transform, geometry = scene.graph[name]
    mesh = scene.geometry[geometry].copy()
    mesh.apply_transform(transform)
    mesh.apply_scale(1000)
    items[name] = mesh

def draw_mesh(ax, mesh, offset=(0,0,0), color=None):
    if not hasattr(ax,'_cad_meshes'): ax._cad_meshes=[]
    ax._cad_meshes.append((mesh,offset,color))

def depth_render(fig,ax):
    """Orthographic depth buffer; avoids painter-order artefacts in CAD holes."""
    box=ax.get_window_extent();x0,y0=int(box.x0),int(box.y0)
    width,height=int(box.width)+1,int(box.height)+1
    rgb=np.full((height,width,3),255,dtype=np.uint8)
    depth=np.full((height,width),-np.inf,dtype=np.float32)
    az,el=np.deg2rad([ax.azim,ax.elev])
    eye=np.array([np.cos(az)*np.cos(el),np.sin(az)*np.cos(el),np.sin(el)])
    light = np.array([-.35,-.6,.72]); light /= np.linalg.norm(light)
    for mesh,offset,color in ax._cad_meshes:
        verts=mesh.vertices+np.array(offset)
        px,py,_=proj3d.proj_transform(*verts.T,ax.get_proj())
        xy=ax.transData.transform(np.column_stack([px,py]))-[x0,y0]
        zz=verts@eye
        normals=mesh.face_normals
        shade=.60+.40*np.clip(normals@light,0,1)
        base=np.array(color if color is not None else mesh.visual.main_color[:3]/255)
        colors=(np.clip(base[None,:]*shade[:,None],0,1)*255).astype(np.uint8)
        for f,normal,c in zip(mesh.faces,normals,colors):
            if normal@eye<=1e-7: continue
            a,b,cxy=xy[f]
            lo=np.maximum(np.floor(np.min(xy[f],axis=0)).astype(int),[0,0])
            hi=np.minimum(np.ceil(np.max(xy[f],axis=0)).astype(int),[width-1,height-1])
            if np.any(hi<lo): continue
            den=(b[1]-cxy[1])*(a[0]-cxy[0])+(cxy[0]-b[0])*(a[1]-cxy[1])
            if abs(den)<1e-8: continue
            yy,xx=np.mgrid[lo[1]:hi[1]+1,lo[0]:hi[0]+1]
            xx=xx+.5;yy=yy+.5
            w0=((b[1]-cxy[1])*(xx-cxy[0])+(cxy[0]-b[0])*(yy-cxy[1]))/den
            w1=((cxy[1]-a[1])*(xx-cxy[0])+(a[0]-cxy[0])*(yy-cxy[1]))/den
            w2=1-w0-w1
            z=w0*zz[f[0]]+w1*zz[f[1]]+w2*zz[f[2]]
            view=depth[lo[1]:hi[1]+1,lo[0]:hi[0]+1]
            hit=(w0>=-1e-5)&(w1>=-1e-5)&(w2>=-1e-5)&(z>view)
            view[hit]=z[hit]
            rgb[lo[1]:hi[1]+1,lo[0]:hi[0]+1][hit]=c
    ax.patch.set_alpha(0)
    fig.figimage(rgb, xo=x0,yo=y0,origin='lower',zorder=-5)

def frame(title, subtitle, bounds, elev=22, azim=-53, size=(13,9)):
    fig=plt.figure(figsize=size,facecolor='white')
    ax=fig.add_axes([0,.05,1,.84],projection='3d',computed_zorder=True)
    ax.set_proj_type('ortho')
    ax.view_init(elev=elev,azim=azim)
    for setter,(lo,hi) in zip([ax.set_xlim,ax.set_ylim,ax.set_zlim],bounds): setter(lo,hi)
    ax.set_box_aspect([b-a for a,b in bounds]);ax.set_axis_off()
    fig.text(.055,.95,title,fontsize=22,weight='bold',color='#203440')
    fig.text(.055,.91,subtitle,fontsize=11,color='#55616a')
    fig.text(.055,.025,'C920 / V-U0028  •  30 November 2026  •  CAD prototype; physical fit test required',fontsize=9,color='#657078')
    return fig,ax

def save(fig,name):
    fig.set_dpi(180);fig.canvas.draw()
    for ax in fig.axes:
        if hasattr(ax,'_cad_meshes'): depth_render(fig,ax)
    fig.savefig(OUT/name,dpi=180,facecolor='white');plt.close(fig)

fig,ax=frame('C920 removable camera mount','Existing bridge in grey · fixed mount in blue · removable camera cassette in amber', [(-178,178),(-178,58),(420,550)])
for name,m in items.items(): draw_mesh(ax,m)
ax.quiver(0,-129,430,0,0,-20,color='#b77c2d',arrow_length_ratio=.25,linewidth=2)
ax.text(0,-137,408,'Towards belt',fontsize=10,color='#8c5b1c')
save(fig,'ASSEMBLED_VIEW.png')

# Explode printed parts, preserving exact shape and numbering from the print files.
offsets={1:(0,0,88),2:(0,0,-25),3:(0,0,58),4:(0,-25,0),5:(0,-70,0),6:(0,-150,-3),7:(0,-112,12),8:(0,-150,-38)}
fig,ax=frame('Assembly order and removable cassette','Numbered parts match 01_PRINT · hardware omitted for clarity · camera model shown intact', [(-180,180),(-345,65),(385,630)], elev=25,azim=-48,size=(14,11))
for name,m in items.items():
    if name.startswith('REFERENCE_'): continue
    if name.startswith('C920_reference_'): off=(0,-150,-3)
    elif name.startswith('existing_'): off=(0,0,0)
    else:
        i=next(k for k in range(1,9) if name in [p.name[3:-5] for p in (ROOT/'04_SOURCE').glob(f'{k:02d}_*.step')])
        off=offsets[i]
    draw_mesh(ax,m,off)
for i,off in offsets.items():
    path=next((ROOT/'04_SOURCE').glob(f'{i:02d}_*.step'))
    name=path.stem[3:];m=items[name];pt=m.bounds.mean(axis=0)+off
    pt[0]=max(m.bounds[1,0]+off[0]+7,pt[0]);pt[2]+=3
    ax.text(*pt,str(i).zfill(2),fontsize=13,weight='bold',color='#183c50',bbox=dict(boxstyle='circle,pad=.22',fc='white',ec='#9aa9ad',lw=.6))
fig.text(.06,.105,'01  Upper clamp + arm       02  Underside keeper       03  12 mm shim       04  Sliding hanger',fontsize=10,color='#203440')
fig.text(.06,.078,'05  Height receiver       06  Rear cradle       07  Quick-release plate       08  Front keeper',fontsize=10,color='#203440')
save(fig,'EXPLODED_VIEW.png')

# Side orthographic drawing from exact mesh projection. Dimensions are datums,
# not a claim that the optical entrance pupil is at the front-glass surface.
fig=plt.figure(figsize=(12,9),facecolor='white');ax=fig.add_axes([.1,.12,.82,.74])
for name,m in items.items():
    col=tuple(float(v)/255 for v in m.visual.main_color[:3])
    lo,hi=m.bounds
    if name.startswith('REFERENCE_'): continue
    # Mesh-derived side silhouette is rendered as projected triangles.
    from matplotlib.collections import PolyCollection
    polygons=m.vertices[m.faces][:,:,[1,2]]
    ax.add_collection(PolyCollection(polygons,facecolors=[col],edgecolors='none',alpha=1))
ax.plot([-245,90],[80,80],color='#223f4b',lw=3)
ax.fill_between([-245,90],65,80,color='#e5e9e9')
ax.plot([-129,-129],[80,430],color='#bc8233',lw=1.2,ls='--')
ax.annotate('',xy=(-220,430),xytext=(-220,80),arrowprops=dict(arrowstyle='<->',color='#243f4d'))
ax.plot([-223,-129],[430,430],color='#9aa9af',lw=.8)
ax.text(-230,255,'350 mm nominal',rotation=90,va='center',ha='right',fontsize=13,color='#243f4d')
ax.text(-125,386,'Front glass faces the belt\nHeight adjustment: ±20 mm',fontsize=11,color='#243f4d')
ax.text(-125,325,'Fore–aft adjustment: ±22 mm\nWide image axis across the belt',fontsize=11,color='#243f4d')
ax.text(-234,99,'Belt surface datum: Z = 80 mm',fontsize=10,color='#52646d')
ax.annotate('Existing bridge / top platform',xy=(-4,510),xytext=(18,565),fontsize=10,arrowprops=dict(arrowstyle='-',color='#52646d'),color='#52646d')
ax.set_xlim(-260,150);ax.set_ylim(40,590);ax.set_aspect('equal');ax.axis('off')
fig.text(.07,.95,'Height and camera alignment',fontsize=22,weight='bold',color='#203440')
fig.text(.07,.905,'Side view · dimensions in mm · verify the belt datum on the assembled station',fontsize=11,color='#55616a')
fig.text(.07,.055,'The front glass is a mechanical reference, not the optical entrance pupil. Recalibrate the installed stream.',fontsize=10,color='#52646d')
save(fig,'SIDE_HEIGHT_AND_CLEARANCES.png')

fig=plt.figure(figsize=(12,6),facecolor='white')
for j,label in enumerate('ABC'):
    m=trimesh.load_mesh(next((ROOT/'01_PRINT').glob(f'PRINT_PLATE_{label}_*.stl')))
    ax=fig.add_subplot(1,3,j+1,projection='3d')
    ax.view_init(elev=65,azim=-70);draw_mesh(ax,m,color=np.array([.25,.46,.55]))
    ax.set_xlim(0,215);ax.set_ylim(0,215);ax.set_zlim(0,85);ax.set_box_aspect([215,215,85]);ax.set_axis_off()
    ax.set_title(f'Plate {label}',fontsize=14,color='#203440')
fig.suptitle('Three prepared print plates',fontsize=22,weight='bold',color='#203440')
fig.text(.06,.13,'Print the three plates OR the eight individual parts, once each. Fit coupons come first.',fontsize=12,color='#203440')
fig.text(.06,.065,'Nominal 215 × 215 mm bed; check your slicer profile. STL units: mm. Brims/supports are added in the slicer.',fontsize=10,color='#55616a')
save(fig,'PRINT_PLATES.png')

fig,ax=frame('Camera housing and clear lens opening','Underside view · contoured end supports · original folding clip stays attached', [(-78,78),(-165,-78),(417,493)], elev=-30,azim=-63,size=(12,8))
for name,m in items.items():
    if name.startswith('C920_') or name.startswith('REFERENCE_M3') or name.startswith('REFERENCE_M4') or name.startswith('REFERENCE_STEEL') or name=='HEIGHT_AND_DOWEL_RECEIVER': draw_mesh(ax,m)
save(fig,'CAMERA_CRADLE_UNDERSIDE.png')
