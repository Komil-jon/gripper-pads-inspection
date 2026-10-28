"""Optional native Blender re-renderer for the SAME scene poses and contact faces.
Syntax checked here; not executed in Blender in the generating environment.
Run using Blender's Python, not system Python. See Render_20_in_Blender.command.
"""
import bpy,sys,json,struct,hashlib,argparse,math
from pathlib import Path
import numpy as np
from mathutils import Matrix,Vector
parser=argparse.ArgumentParser();parser.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[1]);parser.add_argument('--count',type=int,default=20);parser.add_argument('--start',type=int,default=1);parser.add_argument('--samples',type=int,default=32)
args=parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []);root=args.root;out=root/'blender_output'
for d in ['images','target_instances','contact_instances','all_components','metadata']:(out/d).mkdir(parents=True,exist_ok=True)
A=json.loads((root/'configs/confirmed_contact_faces.json').read_text());plan=json.loads((root/'data/synthetic_v1/scene_plan.json').read_text());model_cache={}
def load_model(name):
 if name in model_cache:return model_cache[name]
 b=(root/'assets'/name).read_bytes();n=struct.unpack_from('<I',b,80)[0]
 if len(b)==84+50*n:
  dt=np.dtype([('n','<f4',(3,)),('v','<f4',(3,3)),('a','<u2')]);t=np.frombuffer(b,dt,offset=84)['v'].astype(float)
 else:t=np.array([list(map(float,l.split()[1:4])) for l in b.decode().splitlines() if l.strip().startswith('vertex')]).reshape(-1,3,3)
 t*=.001 if np.ptp(t.reshape(-1,3),axis=0).max()>1 else 1.
 idx=next((i for i,a in enumerate(A) if a['filename']==name),None);faces=set()
 if idx is not None:
  assert hashlib.sha256(b).hexdigest()==A[idx]['source_sha256'];faces=set(A[idx]['face_indices']);R=np.array([[0,1,0],[1,0,0],[0,0,-1.]]) if idx in [6,7] else np.diag([1.,-1.,-1.]);t=t@R.T
 t-=(t.reshape(-1,3).min(0)+t.reshape(-1,3).max(0))/2;model_cache[name]=(t,faces);return t,faces

def rgb_material(name,colour,roughness,texture=False):
 m=bpy.data.materials.new(name);m.diffuse_color=(*colour,1);m.use_nodes=True;nodes=m.node_tree.nodes;links=m.node_tree.links;p=nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(*colour,1);p.inputs['Roughness'].default_value=roughness
 if texture:
  tc=nodes.new('ShaderNodeTexCoord');noise=nodes.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=700.;noise.inputs['Detail'].default_value=2.;links.new(tc.outputs['Generated'],noise.inputs['Vector']);bump=nodes.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.13;bump.inputs['Distance'].default_value=.000025;links.new(noise.outputs['Fac'],bump.inputs['Height']);links.new(bump.outputs['Normal'],p.inputs['Normal'])
 return m

def object_mesh(name,t):
 mesh=bpy.data.meshes.new(name);mesh.from_pydata(t.reshape(-1,3).tolist(),[],np.arange(len(t)*3).reshape(-1,3).tolist());mesh.update();o=bpy.data.objects.new(name,mesh);bpy.context.collection.objects.link(o);return o

def point_at(o,target):o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler()

def read_mask(path):
 im=bpy.data.images.load(str(path),check_existing=False);im.colorspace_settings.name='Non-Color';buf=np.empty(len(im.pixels),np.float32);im.pixels.foreach_get(buf);v=np.rint(buf.reshape(im.size[1],im.size[0],im.channels)[:,:,0]*255).astype('uint8');bpy.data.images.remove(im);return v

bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene;scene.render.resolution_x=1024;scene.render.resolution_y=768;scene.render.resolution_percentage=100;scene.render.image_settings.file_format='PNG';scene.render.image_settings.color_depth='8';scene.render.film_transparent=False;scene.unit_settings.system='METRIC'
use_metal=False
try:
 pref=bpy.context.preferences.addons['cycles'].preferences;pref.compute_device_type='METAL';pref.get_devices()
 for dev in pref.devices:dev.use=dev.type=='METAL';use_metal|=dev.type=='METAL'
except Exception:pass

coco={'images':[],'annotations':[],'categories':[{'id':1,'name':'target_fingertip'},{'id':2,'name':'contact_surface'}]};aid=1
selected=plan[args.start-1:args.start-1+args.count]
for s in selected:
 bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
 for pool in [bpy.data.meshes,bpy.data.materials,bpy.data.cameras,bpy.data.lights,bpy.data.worlds]:
  for block in list(pool):
   if block.users==0:pool.remove(block)
 scene.render.engine='CYCLES';scene.cycles.samples=args.samples;scene.cycles.use_denoising=True;scene.cycles.seed=s['seed']%2147483647;scene.cycles.device='GPU' if use_metal else 'CPU';scene.render.image_settings.color_mode='RGB';scene.view_settings.view_transform='Standard';scene.view_settings.look='None';scene.view_settings.exposure=math.log2(s['exposure']);scene.view_settings.gamma=1.
 world=bpy.data.worlds.new('World');world.use_nodes=True;world.node_tree.nodes['Background'].inputs['Color'].default_value=(.8,.81,.8,1);world.node_tree.nodes['Background'].inputs['Strength'].default_value=s['ambient'];scene.world=world
 floor=object_mesh('Floor',np.array([[[-2,-2,0],[2,-2,0],[2,2,0]],[[-2,-2,0],[2,2,0],[-2,2,0]]],float));bg=s['background_index'];base=[[.60,.60,.58],[.67,.57,.43],[.48,.34,.22],[.77,.78,.75],[.4,.29,.17],[.5,.53,.56]][bg];fm=rgb_material('Floor material',base,.95,True);floor.data.materials.append(fm)
 if bg<2:
  tex=fm.node_tree.nodes.new('ShaderNodeTexImage');tex.image=bpy.data.images.load(str(root/'assets'/['image-1793183082809.jpg','image-1793183220341.jpg'][bg]),check_existing=True);tex.extension='REPEAT';uv=floor.data.uv_layers.new(name='UVMap')
  for poly in floor.data.polygons:
   for li in poly.loop_indices:
    v=floor.data.vertices[floor.data.loops[li].vertex_index].co;uv.data[li].uv=((v.x+2)*2.25,(v.y+2)*2.25)
  fm.node_tree.links.new(tex.outputs['Color'],fm.node_tree.nodes.get('Principled BSDF').inputs['Base Color'])
 records=[(floor,0,False,[])]
 for o in s['objects']:
  t,faces=load_model(o['filename']);t=t@np.array(o['rotation']).T+o['translation_m'];ob=object_mesh('instance_'+str(o['instance_id']),t)
  body=rgb_material('body',o['base_colour'],o['roughness'],o['print_texture']);contact=body.copy();contact.name='contact';ob.data.materials.append(body);ob.data.materials.append(contact)
  for poly in ob.data.polygons:poly.material_index=1 if poly.index in faces else 0
  records.append((ob,o['instance_id'],o['target'],faces))
 # The generated metadata camera matrix uses OpenGL -Z, same convention as Blender cameras.
 meta=json.loads((root/'data/synthetic_v1/metadata'/f"{s['scene_id']}.json").read_text());camdata=bpy.data.cameras.new('Camera');cam=bpy.data.objects.new('Camera',camdata);bpy.context.collection.objects.link(cam);cam.matrix_world=Matrix(meta['camera_to_world']);camdata.type='PERSP';camdata.sensor_fit='VERTICAL';camdata.sensor_height=24.;camdata.lens=12./math.tan(math.radians(s['yfov_deg'])/2);camdata.clip_start=.01;camdata.clip_end=10.;scene.camera=cam
 for name,loc,power,size in [('Key',s['key_position_m'],45*s['key_intensity'],.09),('Fill',[.4,.1,.6],20.,.2)]:
  ld=bpy.data.lights.new(name,'AREA');ld.energy=power;ld.shape='DISK';ld.size=size;ld.color=s['light_colour'] if name=='Key' else (1,1,1);lo=bpy.data.objects.new(name,ld);bpy.context.collection.objects.link(lo);lo.location=loc;point_at(lo,(0,0,0))
 stem=s['scene_id'];scene.render.filepath=str(out/'images'/f'{stem}.png');bpy.ops.render.render(write_still=True)
 # Flat, unlit ID passes. No RGB mask colours are baked into the training image.
 scene.render.engine='BLENDER_WORKBENCH';scene.display.render_aa='OFF';sh=scene.display.shading;sh.light='FLAT';sh.color_type='MATERIAL';sh.show_shadows=False;sh.show_cavity=False;sh.show_specular_highlight=False;sh.show_object_outline=False;sh.show_backface_culling=False;sh.background_type='VIEWPORT';sh.background_color=(0,0,0);scene.view_settings.view_transform='Raw';scene.view_settings.exposure=0.;scene.view_settings.gamma=1.;scene.render.image_settings.color_mode='BW'
 result={};valid={0,*[o['instance_id'] for o in s['objects']]}
 for kind in ['all_components','target_instances','contact_instances']:
  for ob,iid,target,faces in records:
   for j,m in enumerate(ob.data.materials):
    value=iid if kind=='all_components' or (target and (kind=='target_instances' or j==1)) else 0
    m.diffuse_color=(value/255.,value/255.,value/255.,1.)
  path=out/kind/f'{stem}.png';scene.render.filepath=str(path);bpy.ops.render.render(write_still=True);mask=read_mask(path)
  if not set(np.unique(mask))<=valid:raise RuntimeError(f'{stem}: unexpected mask values. Stop and check Blender colour settings.')
  result[kind]=mask
 if np.any((result['contact_instances']>0)&(result['contact_instances']!=result['target_instances'])):raise RuntimeError('Contact/parent mask mismatch')
 coco['images'].append({'id':s['image_id'],'file_name':f'images/{stem}.png','width':1024,'height':768})
 for o in s['objects']:
  if not o['target']:continue
  for cat,kind in [(1,'target_instances'),(2,'contact_instances')]:
   mask=result[kind]==o['instance_id']
   if not mask.any():continue
   flat=mask.ravel(order='F').astype('uint8');bounds=np.r_[0,np.flatnonzero(flat[1:]!=flat[:-1])+1,len(flat)];counts=np.diff(bounds).astype(int).tolist()
   if flat[0]:counts=[0]+counts
   y,x=np.where(mask);bb=[int(x.min()),int(y.min()),int(x.max()-x.min()+1),int(y.max()-y.min()+1)]
   coco['annotations'].append({'id':aid,'image_id':s['image_id'],'category_id':cat,'instance_id':o['instance_id'],'segmentation':{'size':[768,1024],'counts':counts},'area':int(mask.sum()),'bbox':bb,'iscrowd':0});aid+=1
 meta['renderer']='Blender '+bpy.app.version_string+' / Cycles RGB + Workbench flat ID masks';meta['mask_validation']='valid IDs; contact subset of matching target';meta['blender_appearance_note']='Re-rendered materials/lighting; not pixel-identical to included EGL images. Use ONLY new masks with these new images.';(out/'metadata'/f'{stem}.json').write_text(json.dumps(meta,indent=2));print('Finished Blender scene',stem,flush=True)
(out/'annotations_coco.json').write_text(json.dumps(coco))
print('Completed',len(selected),'scenes in',out,flush=True)
