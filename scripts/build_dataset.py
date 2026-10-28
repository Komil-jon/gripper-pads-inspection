"""Generate the approved gripper dataset from exact STL triangles.
Linux EGL renderer. See README for Blender/Mac instructions and limits.
"""
import os
os.environ.setdefault('PYOPENGL_PLATFORM','egl');os.environ.setdefault('LP_NUM_THREADS','2');os.environ.setdefault('OPENBLAS_NUM_THREADS','1')
import argparse,json,struct,hashlib,io
from pathlib import Path
import numpy as np
if not hasattr(np,'infty'):np.infty=np.inf
import trimesh,pyrender
from scipy.spatial.transform import Rotation
from PIL import Image,ImageDraw,ImageFilter
P=argparse.ArgumentParser();P.add_argument('--assets',type=Path,required=True);P.add_argument('--out',type=Path,required=True);P.add_argument('--worker',type=int,default=0);P.add_argument('--workers',type=int,default=1);P.add_argument('--plan-only',action='store_true');args=P.parse_args();OUT=args.out;OUT.mkdir(parents=True,exist_ok=True);HERE=Path(__file__).resolve().parent;W,H=1024,768
for d in ['images','target_instances','contact_instances','all_components','overlays','metadata']:(OUT/d).mkdir(exist_ok=True)
A=json.loads((HERE.parent/'configs/confirmed_contact_faces.json').read_text())
def read_stl(p):
 b=p.read_bytes();n=struct.unpack_from('<I',b,80)[0]
 if len(b)==84+50*n:
  dt=np.dtype([('n','<f4',(3,)),('v','<f4',(3,3)),('a','<u2')]);t=np.frombuffer(b,dt,offset=84)['v'].astype(float)
 else:t=np.array([list(map(float,l.split()[1:4])) for l in b.decode().splitlines() if l.strip().startswith('vertex')]).reshape(-1,3,3)
 scale=.001 if np.ptp(t.reshape(-1,3),axis=0).max()>1 else 1.;return t*scale,hashlib.sha256(b).hexdigest(),scale
models=[]
filenames=[a['filename'] for a in A]+['hand-e-fingertip-holders.stl','finger-extender.stl','C3-to-C4-fingertip-converter.stl','hand-e-bin-picking-fingers-left.stl','hand-e-bin-picking-fingers-right.stl']
for i,name in enumerate(filenames):
 t,sha,scale=read_stl(args.assets/name);mask=np.zeros(len(t),bool)
 if i<10:assert sha==A[i]['source_sha256'];mask[A[i]['face_indices']]=True
 R=(np.array([[0,1,0],[1,0,0],[0,0,-1.]]) if i in [6,7] else np.diag([1.,-1.,-1.])) if i<10 else np.eye(3)
 t=t@R.T;center=(t.reshape(-1,3).min(0)+t.reshape(-1,3).max(0))/2;t-=center
 models.append(dict(filename=name,t=t,contact=mask,sha256=sha,source_unit_to_m=scale,canonical_rotation=R.tolist(),canonical_center_m=center.tolist()))

def rotation(orientation,yaw):return Rotation.from_euler('z',yaw,degrees=True).as_matrix()@Rotation.from_euler('xyz',{'up':[0,0,0],'back':[180,0,0],'side':[0,90,0]}[orientation],degrees=True).as_matrix()
def transformed(o):
 m=models[o['model_index']];return m['t']@np.array(o['rotation']).T+o['translation_m']

def make_plan():
 rng=np.random.default_rng(2801026);types=['empty']*30+['hardware']*60+['single']*120+['pair']*120+['mixed']*150+['stack']*60+['backside']*60;rng.shuffle(types);usage=np.zeros(10,int);plan=[]
 def target_index():
  choices=np.flatnonzero(usage==usage.min());i=int(rng.choice(choices));usage[i]+=1;return i
 for si,kind in enumerate(types,1):
  if kind=='empty':ids=[]
  elif kind=='hardware':ids=rng.choice(np.arange(10,15),size=int(rng.integers(1,6)),replace=False).tolist()
  else:
   nt={'single':1,'pair':2,'mixed':int(rng.integers(1,5)),'stack':2,'backside':1}[kind];ids=[target_index() for _ in range(nt)]
   if kind in ['mixed','backside']:ids+=rng.choice(np.arange(10,15),size=int(rng.integers(1,min(4,7-nt))),replace=False).tolist()
  objs=[];centres=[];radii=[]
  for ii,mi in enumerate(ids):
   ori=str(rng.choice(['up','back','side'],p=[.76,.12,.12]))
   if kind=='stack':ori='up'
   if kind=='backside' and ii==0:ori='back'
   yaw=float(rng.uniform(-180,180));rot=rotation(ori,yaw);v=(models[mi]['t']@rot.T).reshape(-1,3);rad=float(np.max(np.linalg.norm(v[:,:2],axis=1)))
   if kind=='stack':xy=np.array([0.,0.]) if ii==0 else rng.uniform(-.006,.006,2)
   elif len(ids)==1:xy=rng.uniform(-.018,.018,2)
   else:
    for attempt in range(10000):
     xy=rng.uniform([-.115,-.082],[.115,.082]);ok=all(np.linalg.norm(xy-c)>rad+r+.002 for c,r in zip(centres,radii))
     if ok:break
    else:raise RuntimeError('Could not place objects without collision')
   lift=float(np.max(transformed(objs[0])[:,:,2])) if kind=='stack' and ii==1 else 0.
   translation=[float(xy[0]),float(xy[1]),float(-v[:,2].min()+lift)]
   palette=str(rng.choice(['white','grey','dark'],p=[.35,.45,.20]));base={'white':.79,'grey':.27,'dark':.065}[palette];jitter=rng.uniform(.88,1.12)*rng.uniform(.98,1.02,3);rgb=np.clip(base*jitter,.025,.93).tolist()
   o=dict(instance_id=ii+1,model_index=mi,filename=models[mi]['filename'],target=mi<10,orientation=ori,yaw_deg=yaw,rotation=rot.tolist(),translation_m=translation,colour_name=palette,base_colour=rgb,roughness=float(rng.uniform(.55,.96)),print_texture=bool(rng.random()<.8),material_seed=int(rng.integers(2**31)),radius_m=rad)
   objs.append(o);centres.append(xy);radii.append(rad)
  angle=float(rng.choice([90,60,45,30,10],p=[.40,.22,.20,.12,.06]));az=float(rng.uniform(-180,180));spread=max([np.linalg.norm(c)+r for c,r in zip(centres,radii)]+[.04]);distance=max(.23,spread*3.4)*float(rng.uniform(.90,1.15))
  if angle<=30:distance*=1.08
  yfov=float(rng.uniform(36,48));seed=int(rng.integers(2**31));bg=int(rng.integers(0,6));exposure=float(rng.uniform(.80,1.12));severe=bool(rng.random()<.08)
  if severe:exposure*=float(rng.choice([.62,1.2]))
  plan.append(dict(scene_id=f'syn_{si:04d}',image_id=si,scenario=kind,seed=seed,objects=objs,background_index=bg,camera_elevation_deg=angle,camera_azimuth_deg=az,camera_distance_m=distance,yfov_deg=yfov,aim_point_m=[float(rng.uniform(-.008,.008)),float(rng.uniform(-.006,.006)),.012],key_intensity=float(rng.uniform(1.3,3.2)),ambient=float(rng.uniform(.13,.30)),key_position_m=[float(rng.uniform(-.4,.4)),float(rng.uniform(-.4,.4)),float(rng.uniform(.3,.6))],light_colour=[1.,float(rng.uniform(.91,1.)),float(rng.uniform(.85,1.))],exposure=exposure,blur_radius=float(rng.choice([0.,.2,.4],p=[.7,.2,.1])),noise_sigma=float(rng.uniform(.15,1.8)),jpeg_quality=int(rng.integers(90,97))))
 # Stratified diagnostic synthetic split. Real specimens/sessions must be split separately.
 for kind in sorted(set(types)):
  inds=[i for i,x in enumerate(plan) if x['scenario']==kind];rng.shuffle(inds);a=int(len(inds)*.8);b=int(len(inds)*.1)
  for k,i in enumerate(inds):plan[i]['split']='train' if k<a else ('val_synthetic' if k<a+b else 'test_synthetic')
 return plan
plan_path=OUT/'scene_plan.json'
if args.plan_only:
 plan=make_plan();plan_path.write_text(json.dumps(plan,indent=2));print('Wrote',len(plan),'scenes');raise SystemExit
plan=json.loads(plan_path.read_text())

def pose(eye,target):
 z=np.array(eye)-target;z/=np.linalg.norm(z);x=np.cross([0,1,0],z);x/=np.linalg.norm(x);y=np.cross(z,x);M=np.eye(4);M[:3,:3]=np.column_stack([x,y,z]);M[:3,3]=eye;return M

def save_png(image,path):
 b=io.BytesIO();image.save(b,format='PNG');path.write_bytes(b.getvalue())

def background(kind,rng):
 if kind<2:
  name=['image-1793183082809.jpg','image-1793183220341.jpg'][kind];im=Image.open(args.assets/name).convert('RGB');w,h=im.size;side=int(min(w,h)*rng.uniform(.65,1.));x=int(rng.integers(0,w-side+1));y=int(rng.integers(0,h-side+1));im=im.crop((x,y,x+side,y+side)).resize((512,512));im=im.rotate(int(rng.choice([0,90,180,270])))
  arr=np.array(im).astype(float);blur=np.array(im.filter(ImageFilter.GaussianBlur(45))).astype(float);arr=arr/(blur+1)*blur.mean((0,1));arr*=rng.uniform(.90,1.10);return Image.fromarray(np.clip(arr,0,255).astype('uint8')),name
 base=np.array([[177,148,113],[224,225,221],[145,120,89],[169,174,179]][kind-2],float);base*=rng.uniform(.85,1.1);noise=rng.normal(0,2.8,(512,512,1));coarse=Image.fromarray(np.clip(rng.normal(128,20,(16,16)),0,255).astype('uint8')).resize((512,512),Image.Resampling.BICUBIC);noise+=((np.asarray(coarse).astype(float)-128)*.15)[:,:,None]
 if kind==4:
  xx,yy=np.meshgrid(np.arange(512),np.arange(512));grain=3*np.sin(xx*.12+3*np.sin(yy*.005));noise+=grain[:,:,None]
 arr=np.clip(base+noise,0,255).astype('uint8');im=Image.fromarray(arr);d=ImageDraw.Draw(im)
 for _ in range(int(rng.integers(10,35))):
  x,y=rng.integers(0,512,2);dx,dy=rng.integers(-60,60,2);c=tuple(np.clip(base-rng.uniform(5,15),0,255).astype(int));d.line((int(x),int(y),int(x+dx),int(y+dy)),fill=c,width=1)
 return im,['cardboard','white bench','wood-like','grey bench'][kind-2]

def material(o):
 rng=np.random.default_rng(o['material_seed']);N=256;yy=np.arange(N)[:,None];variation=rng.normal(0,.018,(N,N,1));variation+=.016*np.sin(yy*2*np.pi/rng.uniform(2.,6.))[:,:,None];base=np.array(o['base_colour'])[None,None,:];albedo=np.clip(base*(1+variation)*255,0,255).astype('uint8')
 # Very shallow printer-like normal variation, not crack/scratch geometry.
 norm=np.full((N,N,3),128.,float);norm[:,:,2]=255;norm[:,:,0]+=rng.normal(0,1.0,(N,N));norm[:,:,1]+=2.8*np.cos(yy*2*np.pi/4.)+rng.normal(0,1.,(N,N));norm=np.clip(norm,0,255).astype('uint8')
 return pyrender.MetallicRoughnessMaterial(baseColorTexture=pyrender.Texture(source=albedo,source_channels='RGB'),normalTexture=pyrender.Texture(source=norm,source_channels='RGB') if o['print_texture'] else None,baseColorFactor=[1.,1.,1.,1.],metallicFactor=0.,roughnessFactor=o['roughness'],doubleSided=True)

def mesh(t,mat):
 cr=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);axis=np.argmax(abs(cr),axis=1);uv=np.zeros((len(t),3,2))
 for a,axes in enumerate([[1,2],[0,2],[0,1]]):uv[axis==a]=t[axis==a][:,:,axes]/.02
 tr=trimesh.Trimesh(vertices=t.reshape(-1,3),faces=np.arange(len(t)*3).reshape(-1,3),process=False);tr.visual=trimesh.visual.TextureVisuals(uv=uv.reshape(-1,2));return pyrender.Mesh.from_trimesh(tr,material=mat,smooth=False)

def rle(mask):
 flat=mask.ravel(order='F').astype('uint8');bounds=np.r_[0,np.flatnonzero(flat[1:]!=flat[:-1])+1,len(flat)];counts=np.diff(bounds).astype(int).tolist()
 if flat[0]:counts=[0]+counts
 return {'size':[H,W],'counts':counts}
def bbox(mask):
 y,x=np.where(mask);return [int(x.min()),int(y.min()),int(x.max()-x.min()+1),int(y.max()-y.min()+1)] if len(x) else [0,0,0,0]

renderer=pyrender.OffscreenRenderer(W,H);RF=pyrender.RenderFlags
annotations=[];images=[]
for s in plan:
 if (s['image_id']-1)%args.workers!=args.worker:continue
 rng=np.random.default_rng(s['seed']);stem=s['scene_id'];scene=pyrender.Scene(bg_color=[.8,.81,.80,1.],ambient_light=[s['ambient']]*3);nodes=[]
 tex,source=background(s['background_index'],rng);mat=pyrender.MetallicRoughnessMaterial(baseColorTexture=pyrender.Texture(source=np.asarray(tex),source_channels='RGB'),baseColorFactor=[1.,1.,1.,1.],metallicFactor=0.,roughnessFactor=1.,doubleSided=True)
 floor=trimesh.Trimesh(vertices=[[-2.,-2.,0],[2.,-2.,0],[2.,2.,0],[-2.,2.,0]],faces=[[0,1,2],[0,2,3]],process=False);floor.visual=trimesh.visual.TextureVisuals(uv=[[0,0],[9,0],[9,9],[0,9]]);nodes.append((scene.add(pyrender.Mesh.from_trimesh(floor,material=mat)),0,False,False))
 for o in s['objects']:
  m=models[o['model_index']];t=transformed(o);mat=material(o)
  for contact in [False,True]:
   take=m['contact']==contact
   if take.any():nodes.append((scene.add(mesh(t[take],mat)),o['instance_id'],o['target'],contact and o['target']))
 target=np.array(s['aim_point_m']);el,az=np.deg2rad([s['camera_elevation_deg'],s['camera_azimuth_deg']]);eye=target+s['camera_distance_m']*np.array([np.cos(el)*np.cos(az),np.cos(el)*np.sin(az),np.sin(el)]);cp=pose(eye,target);cam=pyrender.PerspectiveCamera(yfov=np.deg2rad(s['yfov_deg']),znear=.01,zfar=10.);scene.add(cam,pose=cp)
 scene.add(pyrender.DirectionalLight(color=s['light_colour'],intensity=s['key_intensity']),pose=pose(s['key_position_m'],[0,0,0]));scene.add(pyrender.DirectionalLight(color=[1.,1.,1.],intensity=.45),pose=pose([.4,.1,.6],[0,0,0]))
 rgb,_=renderer.render(scene,flags=RF.SHADOWS_DIRECTIONAL|RF.SKIP_CULL_FACES)
 maps={}
 for which in ['all','target','contact']:
  mapping={node:[iid if (which=='all' or (is_target and (which=='target' or is_contact))) else 0,0,0] for node,iid,is_target,is_contact in nodes};im,_=renderer.render(scene,flags=RF.SEG|RF.SKIP_CULL_FACES,seg_node_map=mapping);maps[which]=im[:,:,0]
 whole=maps['target'];contact=maps['contact'];assert not np.any((contact>0)&(contact!=whole))
 rgb=rgb.astype(float)*s['exposure']+rng.normal(0,s['noise_sigma'],rgb.shape);rgb=Image.fromarray(np.clip(rgb,0,255).astype('uint8'))
 if s['blur_radius']:rgb=rgb.filter(ImageFilter.GaussianBlur(s['blur_radius']))
 b=io.BytesIO();rgb.save(b,format='JPEG',quality=s['jpeg_quality'],subsampling=0);(OUT/'images'/f'{stem}.jpg').write_bytes(b.getvalue())
 for folder,im in [('target_instances',whole),('contact_instances',contact),('all_components',maps['all'])]:save_png(Image.fromarray(im),OUT/folder/f'{stem}.png')
 for o in s['objects']:
  iid=o['instance_id'];o['visible_component_pixels']=int((maps['all']==iid).sum());o['visible_target_pixels']=int((whole==iid).sum());o['visible_contact_pixels']=int((contact==iid).sum());o['touches_image_edge']=bool(np.any(maps['all'][0]==iid) or np.any(maps['all'][-1]==iid) or np.any(maps['all'][:,0]==iid) or np.any(maps['all'][:,-1]==iid))
  if not o['target']:continue
  for cat,mask in [(1,whole==iid),(2,contact==iid)]:
   if not mask.any():continue
   annotations.append(dict(id=s['image_id']*100+iid*2+cat,image_id=s['image_id'],category_id=cat,instance_id=iid,segmentation=rle(mask),area=int(mask.sum()),bbox=bbox(mask),iscrowd=0))
 if (s['image_id']<=18 or s['image_id']%30==0):
  ov=np.array(rgb).astype(float);sel=whole>0;ov[sel]=.6*ov[sel]+.4*np.array([20,170,245]);sel=contact>0;ov[sel]=.4*ov[sel]+.6*np.array([255,130,25]);Image.fromarray(ov.astype('uint8')).save(OUT/'overlays'/f'{stem}.jpg',quality=94)
 s['background_source']=source;s['camera_to_world']=cp.tolist();s['projection_matrix']=cam.get_projection_matrix(W,H).tolist();s['renderer']='pyrender 0.1.45 / EGL';s['width']=W;s['height']=H
 (OUT/'metadata'/f'{stem}.json').write_text(json.dumps(s,indent=2));images.append(dict(id=s['image_id'],file_name=f'images/{stem}.jpg',height=H,width=W,split=s['split'],scenario=s['scenario']))
 if len(images)%10==0:print('worker',args.worker,'rendered',len(images),'last',stem,flush=True)
renderer.delete();(OUT/f'annotations_worker_{args.worker}.json').write_text(json.dumps(dict(images=images,annotations=annotations)));print('worker',args.worker,'finished',len(images),flush=True)
