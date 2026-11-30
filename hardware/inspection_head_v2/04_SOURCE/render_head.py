"""Depth-buffer renders of actual shared-head mesh files. No generated concept art."""
from pathlib import Path
import numpy as np
import trimesh
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d import proj3d
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'03_REFERENCE'
scene=trimesh.load(OUT/'SHARED_HEAD_ASSEMBLY.glb',force='scene')
items={}
for name in scene.graph.nodes_geometry:
    transform,geometry=scene.graph[name]
    m=scene.geometry[geometry].copy();m.apply_transform(transform);m.apply_scale(1000)
    items[name]=m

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

def save(fig,name):
    fig.set_dpi(180);fig.canvas.draw()
    for ax in fig.axes:
        if hasattr(ax,'_cad_meshes'): depth_render(fig,ax)
    fig.savefig(OUT/name,dpi=180,facecolor='white');plt.close(fig)

def frame(title,subtitle,bounds,elev=25,azim=-135,size=(14,10)):
    fig=plt.figure(figsize=size,facecolor='white')
    ax=fig.add_axes([0,.08,1,.79],projection='3d',computed_zorder=True)
    ax.set_proj_type('ortho');ax.view_init(elev=elev,azim=azim)
    for setter,(lo,hi) in zip([ax.set_xlim,ax.set_ylim,ax.set_zlim],bounds):setter(lo,hi)
    ax.set_box_aspect([b-a for a,b in bounds]);ax.set_axis_off()
    fig.text(.055,.95,title,fontsize=22,weight='bold',color='#203b35')
    fig.text(.055,.905,subtitle,fontsize=11,color='#55616a')
    fig.text(.055,.025,'30 November 2026  |  Shared PLA prototype  |  Scanner shown as conservative envelope, not detailed OEM CAD',fontsize=9,color='#657078')
    return fig,ax

fig,ax=frame('One shared head, six printed parts','Camera upstream · scanner downstream · one ribbed bridge base · existing frame in grey', [(-180,180),(-178,260),(410,598)])
for n,m in items.items():draw_mesh(ax,m)
ax.text(44,144,576,'scanCONTROL\n2700-100',fontsize=10,color='#253b43')
ax.text(-67,-144,421,'C920',fontsize=11,color='#805314')
save(fig,'SHARED_HEAD_ASSEMBLED.png')

fig,ax=frame('The shared base carries both interfaces','Opposite view · front camera slide · deep rear section with flat scanner panel', [(-180,180),(-178,260),(410,598)],elev=23,azim=-45)
for n,m in items.items():draw_mesh(ax,m)
save(fig,'SHARED_HEAD_OPPOSITE_VIEW.png')

offset={1:(0,0,95),2:(0,0,-32),3:(0,-52,0),4:(0,-125,0),5:(0,-125,-38),6:(-90,40,-10)}
fig,ax=frame('Six parts: separated only where it helps','Flat scanner panel and clamp keeper · indexed camera hanger · one-piece camera cassette + front keeper', [(-180,220),(-325,270),(388,695)],elev=25,azim=-125,size=(15,12))
names=['SHARED_BRIDGE_BASE_AND_SHIM','BRIDGE_UNDERSIDE_KEEPER','INDEXED_CAMERA_HANGER','C920_ONE_PIECE_CASSETTE','C920_FRONT_KEEPER','SCANNER_BROAD_SIDE_PANEL']
for n,m in items.items():
    if n.startswith('HARDWARE_'):continue
    if n in names:off=offset[names.index(n)+1]
    elif n.startswith('C920_'):off=offset[4]
    elif n.startswith('SCANNER_'):off=offset[6]
    else:off=(0,0,0)
    draw_mesh(ax,m,off)
for i,n in enumerate(names,1):
    m=items[n];pt=m.bounds.mean(axis=0)+offset[i];pt[0]=m.bounds[0,0]+offset[i][0]-8
    ax.text(*pt,str(i).zfill(2),fontsize=12,weight='bold',color='#203b35',bbox=dict(boxstyle='circle,pad=.22',fc='white',ec='#a4b0aa',lw=.7))
fig.text(.055,.105,'01 Shared base + shim     02 Underside keeper     03 Indexed hanger',fontsize=11,color='#203b35')
fig.text(.055,.075,'04 Camera cassette     05 Front keeper     06 Scanner panel',fontsize=11,color='#203b35')
save(fig,'SIX_PART_EXPLODED.png')

# Exact exported bed poses. No support/brim geometry is baked into the files.
fig=plt.figure(figsize=(14,7),facecolor='white')
files=sorted((ROOT/'01_PRINT').glob('PRINT_PLATE_*.stl'))
for j,p in enumerate(files):
    m=trimesh.load_mesh(p);ax=fig.add_subplot(1,3,j+1,projection='3d')
    ax.view_init(elev=65,azim=-70);ax.set_proj_type('ortho')
    draw_mesh(ax,m,color=np.array([.22,.45,.36]))
    bed=[330,240,100] if j==0 else [215,215,100]
    ax.set_xlim(0,bed[0]);ax.set_ylim(0,bed[1]);ax.set_zlim(0,bed[2]);ax.set_box_aspect(bed);ax.set_axis_off()
    ax.set_title(['A · S5 · one base','B · UM3 · two flat parts','C · UM3 · three camera parts'][j],fontsize=12,color='#203b35')
fig.suptitle('Print orientation is part of the redesign',fontsize=22,weight='bold',color='#203b35')
fig.text(.055,.13,'A: top face down; shim/ribs grow upward.  B: scanner mating face up.  C: cassette on its broad rear face.',fontsize=11,color='#203b35')
fig.text(.055,.065,'Print these three plates OR the six individual parts. Check your actual slicer profile and layer preview.',fontsize=10,color='#55616a')
save(fig,'PRINT_ORIENTATIONS.png')

# Full installed-height context reuses the repository's actual V12 frame mesh.
full=trimesh.load_mesh(ROOT.parent/'gantry_station_v12/03_REFERENCE/ASSEMBLY_NOT_FOR_PRINT.stl')
fig,ax=frame('Installed height and orientation','Existing V12 printed station reused · camera and scanner on one shared head', [(-235,235),(-180,260),(0,650)],elev=15,azim=-125,size=(13,12))
draw_mesh(ax,full,color=np.array([.68,.71,.70]))
for n,m in items.items():
    if not n.startswith('EXISTING_'):draw_mesh(ax,m)
ax.plot([-55,55],[55,55],[95,95],color='#c25746',lw=2)
ax.plot([0,0],[55,55],[508,95],color='#c25746',ls='--',lw=1)
ax.text(-70,65,110,'Nominal laser line at pad surface',fontsize=9,color='#8f4438')
save(fig,'STATION_CONTEXT.png')
