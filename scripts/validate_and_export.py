from pathlib import Path
import json,hashlib,collections,sys
import numpy as np
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parent;P=Path(sys.argv[1]) if len(sys.argv)>1 else ROOT.parent/'data/synthetic_v1';plan=json.loads((P/'scene_plan.json').read_text());images=[];annotations=[]
for file in sorted(P.glob('annotations_worker_*.json')):
 d=json.loads(file.read_text());images+=d['images'];annotations+=d['annotations']
images.sort(key=lambda x:x['id']);annotations.sort(key=lambda x:x['id']);assert len(images)==600;assert len({x['id'] for x in annotations})==len(annotations)
cats=[{'id':1,'name':'target_fingertip'},{'id':2,'name':'contact_surface'}];coco={'info':{'description':'Gripper dataset v1; 28 October 2026. Synthetic known-design dataset; evaluate final performance on held-out real specimens/sessions.'},'images':images,'annotations':annotations,'categories':cats}
byimage=collections.defaultdict(list)
for a in annotations:byimage[a['image_id']].append(a)
usage=collections.Counter();visible=collections.Counter();contactusage=collections.Counter();colour=collections.defaultdict(collections.Counter);bg=collections.defaultdict(collections.Counter);angles=collections.Counter();splits=collections.Counter();types=collections.Counter();totalobj=0;targetobj=0;negative=0;fully_hidden=0;small=0;edge=0;hashes=set();records=[]
for s in plan:
 stem=s['scene_id'];meta=json.loads((P/'metadata'/f'{stem}.json').read_text());assert meta['seed']==s['seed'];rgb=Image.open(P/'images'/f'{stem}.jpg');rgb.load();assert rgb.size==(1024,768);hashes.add(hashlib.sha256((P/'images'/f'{stem}.jpg').read_bytes()).hexdigest())
 masks={k:np.asarray(Image.open(P/f'{k}_instances'/f'{stem}.png')) for k in ['target','contact']};allmap=np.asarray(Image.open(P/'all_components'/f'{stem}.png'));target=masks['target'];contact=masks['contact'];assert target.shape==contact.shape==allmap.shape==(768,1024)
 assert not np.any((contact>0)&(contact!=target));assert not np.any((target>0)&(target!=allmap));valid={0,*[o['instance_id'] for o in meta['objects']]}
 for a in [target,contact,allmap]:assert set(np.unique(a))<=valid
 if not target.any():negative+=1
 if s['scenario'] in ['empty','hardware']:assert not target.any() and not contact.any()
 for ann in byimage[s['image_id']]:
  counts=ann['segmentation']['counts'];assert sum(counts)==1024*768 and all(v>=0 for v in counts);reconstructed=np.repeat(np.arange(len(counts),dtype='uint8')%2,counts).reshape((768,1024),order='F');mask=masks['target' if ann['category_id']==1 else 'contact']==ann['instance_id'];assert np.array_equal(reconstructed,mask);assert ann['area']==int(mask.sum());yy,xx=np.where(mask);assert ann['bbox']==[int(xx.min()),int(yy.min()),int(xx.max()-xx.min()+1),int(yy.max()-yy.min()+1)]
 for o in meta['objects']:
  totalobj+=1;edge+=o['touches_image_edge']
  if not o['target']:continue
  mi=o['model_index'];targetobj+=1;usage[mi]+=1;colour[mi][o['colour_name']]+=1;bg[mi][s['background_index']]+=1
  if o['visible_target_pixels']>0:visible[mi]+=1
  else:fully_hidden+=1
  if o['visible_contact_pixels']>0:contactusage[mi]+=1
  if 0<o['visible_target_pixels']<100:small+=1
 # Confirm conservative non-intersection outside deliberate stack.
 if s['scenario']!='stack':
  for i,a in enumerate(s['objects']):
   for b in s['objects'][:i]:assert np.linalg.norm(np.array(a['translation_m'][:2])-b['translation_m'][:2])>a['radius_m']+b['radius_m']
 splits[s['split']]+=1;types[s['scenario']]+=1;angles[str(s['camera_elevation_deg'])]+=1;records.append(meta)
assert len(hashes)==600;assert max(usage.values())-min(usage.values())<=1
assert len(visible)==len(contactusage)==10
for mi in range(10):assert len(colour[mi])==3 and len(bg[mi])==6
report={'date':'28 October 2026','images':600,'resolution':[1024,768],'annotations':len(annotations),'components_total':totalobj,'target_instances_total':targetobj,'component_count_range':[min(len(s['objects']) for s in plan),max(len(s['objects']) for s in plan)],'actual_zero_target_images':negative,'fully_occluded_or_offscreen_target_instances':fully_hidden,'visible_target_instances_under_100_pixels':small,'components_touching_image_edge':edge,'splits':dict(splits),'scenario_counts':dict(types),'camera_elevation_counts':dict(angles),'target_design_counts':{str(k+1):v for k,v in sorted(usage.items())},'target_design_visible_counts':{str(k+1):v for k,v in sorted(visible.items())},'target_design_contact_visible_counts':{str(k+1):v for k,v in sorted(contactusage.items())},'colours_by_design':{str(k+1):dict(v) for k,v in sorted(colour.items())},'background_groups_by_design':{str(k+1):dict(v) for k,v in sorted(bg.items())},'checks':{'all_images_decode':True,'all_masks_decode':True,'ids_and_parent_links_valid':True,'all_coco_rle_masks_round_trip_exact':True,'areas_and_bboxes_match':True,'negative_labels_empty':True,'all_designs_all_colours_all_background_groups':True,'target_design_counts_differ_by_at_most_one':True,'no_unintended_nonstack_footprint_intersections':True,'all_rgb_file_hashes_unique':True},'limitations':['No model training or real-world accuracy measurement.','Synthetic diagnostic splits share the known STL designs and texture sources.','Two photographed floor texture sources plus four procedural groups, not six independently photographed environments.','Stack positions are constructed with nonintersecting height bounds, not simulated mechanical stability.','Scale conversion is inferred and still needs a physical dimension check.','Blender re-renderer syntax checked only; not executed here.']}
(P/'annotations_coco.json').write_text(json.dumps(coco));(P/'validation_report.json').write_text(json.dumps(report,indent=2));(P/'scenes.json').write_text(json.dumps(records,indent=2))
for split in splits:
 ids={x['id'] for x in images if x['split']==split};(P/f'annotations_{split}.json').write_text(json.dumps({**coco,'images':[x for x in images if x['id'] in ids],'annotations':[x for x in annotations if x['image_id'] in ids]}));(P/f'{split}.txt').write_text('\n'.join(x['file_name'] for x in images if x['id'] in ids)+'\n')
# Representative previews include the revised neutral material palette.
sel=[1,4,7,10,13,16,30,60,90,120,150,180];font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',18)
for kind in ['images','overlays']:
 board=Image.new('RGB',(1580,1750),'#f4f5f7');d=ImageDraw.Draw(board);d.text((22,18),'Dataset v1 — '+('RGB' if kind=='images' else 'Blue: component / orange: contact surface'),font=font,fill='#182637')
 for k,n in enumerate(sel):
  stem=f'syn_{n:04d}';im=Image.open(P/kind/f'{stem}.jpg');im.load();im=im.resize((500,375));x=20+k%3*520;y=65+k//3*420;board.paste(im,(x,y));s=plan[n-1];d.text((x,y+380),f'{stem} | {s["scenario"]} | {len(s["objects"])} parts',font=font,fill='#182637')
 board.save(P/f'preview_{kind}.jpg',quality=94)
print(json.dumps({k:report[k] for k in ['images','annotations','components_total','target_instances_total','actual_zero_target_images','fully_occluded_or_offscreen_target_instances','visible_target_instances_under_100_pixels','components_touching_image_edge','splits','scenario_counts','target_design_counts']},indent=2))
