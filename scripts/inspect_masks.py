"""Create human-viewable copies of instance-ID PNGs without changing labels."""
from pathlib import Path
import argparse,json
import numpy as np
from PIL import Image,ImageDraw,ImageFont
FOLDERS=('all_components','target_instances','contact_instances')
PALETTE=np.zeros((256,3),dtype=np.uint8)
for i in range(1,256):
 # Stable high-contrast colours; IDs are local to each scene, not design classes.
 PALETTE[i]=[(67*i+170)%191+64,(113*i+40)%191+64,(151*i+10)%191+64]

def colour_mask(mask):
 a=np.asarray(mask)
 if a.ndim!=2 or a.dtype!=np.uint8:raise ValueError('Expected a single-channel uint8 instance map')
 return Image.fromarray(PALETTE[a])

def inspect(dataset,out,scene=None):
 out.mkdir(parents=True,exist_ok=True);stats=[]
 for folder in FOLDERS:
  dest=out/(folder+'_colour');dest.mkdir(exist_ok=True)
  files=[dataset/folder/(scene+'.png')] if scene else sorted((dataset/folder).glob('*.png'))
  if not files:raise FileNotFoundError(dataset/folder)
  for p in files:
   im=Image.open(p);a=np.asarray(im);colour_mask(a).save(dest/p.name)
   stats.append({'scene':p.stem,'folder':folder,'ids':np.unique(a).astype(int).tolist(),'foreground_pixels':int((a>0).sum())})
 (out/'mask_values.json').write_text(json.dumps(stats,indent=2))
 (out/'README.md').write_text('These are coloured viewing copies. Train with the original single-channel instance maps, not these images. Zero is background. Each nonzero integer identifies one scene component. For binary targets use mask == instance_id, not mask / 255. Contact masks may be entirely zero when the surface is hidden. Empty scenes have all-zero masks.\n')
 return len(stats)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--dataset',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--scene');a=p.parse_args();print('Created',inspect(a.dataset,a.output,a.scene),'viewing copies')
