"""Render suggested 3:4 capture compositions from the owner's approved CAD faces.

Illustrations/positioning hints only: never photo labels or measured camera poses.
Requires original STL files, numpy, scipy, matplotlib and Pillow.
"""
from pathlib import Path
import argparse, hashlib, json, math, struct
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import matplotlib
matplotlib.use('Agg')
from matplotlib.figure import Figure
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.collections import PolyCollection
from scipy.spatial import ConvexHull
from build_capture_plan import build_plan

W,H=240,320
DISTRACTORS=['hand-e-fingertip-holders.stl','finger-extender.stl','C3-to-C4-fingertip-converter.stl','hand-e-bin-picking-fingers-left.stl','hand-e-bin-picking-fingers-right.stl']
COLOURS={'PLA':np.array([.85,.84,.79]),'Grey resin':np.array([.38,.42,.47]),'Flexible 50A':np.array([.65,.78,.71])}


def load_model(path,index,face_record):
    raw=path.read_bytes();n=struct.unpack_from('<I',raw,80)[0] if len(raw)>=84 else 0
    if len(raw)==84+50*n:
        dt=np.dtype([('normal','<f4',(3,)),('vertices','<f4',(3,3)),('attributes','<u2')]);tri=np.frombuffer(raw,dt,offset=84)['vertices'].astype(float)
    else:
        tri=np.array([list(map(float,l.split()[1:4])) for l in raw.decode().splitlines() if l.strip().startswith('vertex')]).reshape(-1,3,3)
    if np.ptp(tri.reshape(-1,3),axis=0).max()>1:tri*=.001
    selected=np.zeros(len(tri),bool)
    if face_record:
        if hashlib.sha256(raw).hexdigest()!=face_record['source_sha256']:raise ValueError('CAD hash does not match approved faces: '+path.name)
        selected[face_record['face_indices']]=True
        R=np.array([[0,1,0],[1,0,0],[0,0,-1.]]) if index in [6,7] else np.diag([1.,-1.,-1.]);tri=tri@R.T
    tri-=np.mean([tri.reshape(-1,3).min(0),tri.reshape(-1,3).max(0)],axis=0)
    normals=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]);normals/=np.maximum(np.linalg.norm(normals,axis=1)[:,None],1e-12)
    if face_record and np.average(normals[selected,2])<0:raise ValueError('Approved contact faces are not facing up: '+path.name)
    return tri,selected


def render(task,models,contacts,number):
    rng=np.random.default_rng(20261101+number)
    tilt=20 if '15-25' in task['camera_angle'] else 12 if task['kind']=='failure_search' else 5
    objects=list(task['items'])
    if not objects and 'hardware/distractors' in task['instruction']:
        objects=[{'pad_id':None,'material':'Grey resin','filename':DISTRACTORS[number%len(DISTRACTORS)],'role':'distractor'}]
    count=len(objects)
    if count==1:anchors=[(.5+rng.uniform(-.10,.10),.50+rng.uniform(-.10,.10))];limits=(.55*W,.57*H)
    elif count==2:
        anchors=[(.28,.34),(.72,.67)] if number%2 else [(.29,.67),(.71,.33)];limits=(.39*W,.33*H)
    else:anchors=[(.27,.29),(.73,.32),(.50,.74)];limits=(.34*W,.28*H)
    pieces=[]
    for i,obj in enumerate(objects):
        idx=int(obj['pad_id'][1:])-1 if obj.get('pad_id') else None
        filename=build_plan()['catalog'][idx]['filename'] if idx is not None else obj['filename']
        tri,selected=models[filename];yaw=(task['suggested_yaw_degrees']+i*85+int(rng.integers(-20,21)))%360
        a=math.radians(yaw);R=np.array([[math.cos(a),-math.sin(a),0],[math.sin(a),math.cos(a),0],[0,0,1]])
        t=tri@R.T;b=math.radians(tilt)
        # Orthographic view from above, slightly toward the far side of the table.
        proj=np.stack([t[:,:,0],-math.cos(b)*t[:,:,1]+math.sin(b)*t[:,:,2],math.sin(b)*t[:,:,1]+math.cos(b)*t[:,:,2]],axis=-1)
        mid=(proj[:,:,:2].min((0,1))+proj[:,:,:2].max((0,1)))/2;proj[:,:,:2]-=mid
        extent=np.ptp(proj[:,:,:2],axis=(0,1));pieces.append((obj,filename,proj,selected,yaw,min(limits[0]/extent[0],limits[1]/extent[1])))
    scale=min((p[-1] for p in pieces),default=1)
    fig=Figure(figsize=(W/100,H/100),dpi=100,facecolor='#eef1ef');canvas=FigureCanvasAgg(fig);ax=fig.add_axes([0,0,1,1]);ax.set_xlim(0,W);ax.set_ylim(H,0);ax.set_axis_off();ax.set_facecolor('#eef1ef')
    for x in [W/3,2*W/3]:ax.plot([x,x],[0,H],color='#dfe4e0',lw=.5,zorder=-1)
    for y in [H/3,2*H/3]:ax.plot([0,W],[y,y],color='#dfe4e0',lw=.5,zorder=-1)
    result=[]
    for i,(obj,filename,proj,selected,yaw,_) in enumerate(pieces):
        anchor=np.array(anchors[i])*[W,H];uv=proj[:,:,:2]*scale+anchor;depth=proj[:,:,2].mean(1);order=np.argsort(depth)
        tri3=models[filename][0];norm=np.cross(tri3[:,1]-tri3[:,0],tri3[:,2]-tri3[:,0]);norm/=np.maximum(np.linalg.norm(norm,axis=1)[:,None],1e-12)
        shade=.50+.45*np.abs(norm@np.array([.2,-.4,.89]));base=COLOURS[obj['material']];col=np.tile(base,(len(proj),1));col[selected]=.65*base+.35*np.array([.32,.78,.62]);col*=shade[:,None]
        ax.add_collection(PolyCollection(uv[order],facecolors=np.clip(col[order],0,1),edgecolors='none',antialiaseds=False))
        verts=uv.reshape(-1,2);hull=verts[ConvexHull(verts).vertices]/[W,H]
        if np.min(hull)<.025 or np.max(hull)>.975:raise ValueError('Guide element clipped: '+task['task_id'])
        result.append({'pad_id':obj.get('pad_id'),'material':obj['material'],'filename':filename,'role':obj.get('role','target'),'yaw_degrees':yaw,'centre_uv':list(anchors[i]),'outline_uv':np.round(hull,5).tolist()})
        ax.text(anchor[0],max(14,uv[:,:,1].min()-8),str(i+1),ha='center',va='bottom',fontsize=10,color='#134f3d',weight='bold',bbox={'facecolor':'white','edgecolor':'none','pad':1.2})
    if not objects:ax.text(W/2,H/2,'EMPTY BACKGROUND\nNo target pads',ha='center',va='center',fontsize=12,color='#51655b')
    ax.text(9,13,task['task_id']+'  /  '+task['background'],fontsize=8,color='#355447',weight='bold')
    ax.text(9,H-11,'Suggested view · '+str(tilt)+'° from overhead' if objects else 'Record a normal empty scene',fontsize=6.8,color='#355447')
    canvas.draw();im=Image.fromarray(np.asarray(canvas.buffer_rgba())[:,:,:3].copy());fig.clear()
    return im,{'task_id':task['task_id'],'camera_tilt_degrees':tilt,'camera_view':'from above; mildly toward far side of table','items':result,'guide_only':True,'measured_pose':False,'note':'Approximate arrangement; contact faces up. Small natural position changes are welcome. Guide is never a label.'}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--models',type=Path,required=True);p.add_argument('--contacts',type=Path,required=True);a=p.parse_args()
    root=Path(__file__).resolve().parents[1];out=root/'android/app/src/main/assets/guides';out.mkdir(parents=True,exist_ok=True)
    plan=build_plan();contact_rows=json.loads(a.contacts.read_text());contacts={r['filename']:(i,r) for i,r in enumerate(contact_rows)};models={}
    for filename in [r['filename'] for r in plan['catalog']]+DISTRACTORS:
        idx,record=contacts.get(filename,(None,None));models[filename]=load_model(a.models/filename,idx,record)
    manifest={'schema_version':1,'plan_id':plan['plan_id'],'plan_sha256':plan['plan_sha256'],'guide_type':'CAD-based orthographic illustrations; approximate pose hints, not camera calibration or labels','tile_width':W,'tile_height':H,'tasks':{}}
    for start in range(0,200,20):
        atlas=Image.new('RGB',(W*5,H*4),'#eef1ef');asset=f'guides/atlas{start//20+1:02}.jpg'
        for j,task in enumerate(plan['tasks'][start:start+20]):
            im,guide=render(task,models,contacts,start+j);x,y=j%5*W,j//5*H;atlas.paste(im,(x,y));guide['asset']=asset;guide['rect']={'x':x,'y':y,'width':W,'height':H,'atlas_width':W*5,'atlas_height':H*4};manifest['tasks'][task['task_id']]=guide
        atlas.save(root/'android/app/src/main/assets'/asset,quality=88,optimize=True)
        print('Rendered',start+20,'/ 200',flush=True)
    raw=json.dumps(manifest,sort_keys=True,separators=(',',':')).encode();manifest['guide_sha256']=hashlib.sha256(raw).hexdigest();(out.parent/'scene_guides.json').write_text(json.dumps(manifest,separators=(',',':')))
    print('Finished 200 guide scenes in ten atlases; no photos or labels changed.')

if __name__=='__main__':main()
