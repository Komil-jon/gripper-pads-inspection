import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection
from build_plate import DT
root=Path(__file__).resolve().parent
v=np.fromfile(root/'print/PRINT_5_ADDITIONAL_GRIPPER_FINGERTIPS.stl',dtype=DT,offset=84)['vertices']
# Orthographic oblique projection, with backface culling and flat lighting.
view=np.array([.28,-.7,1.]);view/=np.linalg.norm(view)
u=np.cross([0,0,1],view);u/=np.linalg.norm(u);w=np.cross(view,u)
n=np.cross(v[:,1]-v[:,0],v[:,2]-v[:,0]);keep=(n@view)>0
v=v[keep];n=n[keep];depth=v.mean(1)@view;order=np.argsort(depth)
v=v[order];n=n[order];n/=np.linalg.norm(n,axis=1)[:,None]
light=np.array([-.4,-.5,1.]);light/=np.linalg.norm(light)
shade=.35+.65*np.maximum(0,n@light)
colors=shade[:,None]*np.array([.85,.60,.25])[None,:]
xy=np.stack([v@u,v@w],axis=2)
fig,ax=plt.subplots(figsize=(13,8));fig.patch.set_facecolor('#f7f5ef');ax.set_facecolor('#f7f5ef')
ax.add_collection(PolyCollection(xy,facecolors=colors,edgecolors='none',antialiased=False))
ax.autoscale();ax.set_aspect('equal');ax.axis('off')
ax.set_title('Additional mechanical gripper fingertips | 5 pieces',loc='left',fontsize=18,pad=18)
fig.text(.06,.06,'Two textured tips  /  Two precision pinch tips  /  One MAGPIE finger\nOriginal scale preserved. Plate envelope: 186.4 × 87.4 × 18.0 mm.',fontsize=11,color='#444444')
fig.savefig(root/'PRINT_LAYOUT.png',dpi=130,bbox_inches='tight');plt.close(fig)
print('rendered',len(v),'visible triangles')
