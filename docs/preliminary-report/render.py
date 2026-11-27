import sys, numpy as np
import os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from stl import load
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
def shade(tris, base, light=np.array([0.4,-0.6,0.8])):
    n=np.cross(tris[:,1]-tris[:,0], tris[:,2]-tris[:,0]); l=np.linalg.norm(n,axis=1,keepdims=True); l[l==0]=1; n/=l
    light=light/np.linalg.norm(light); k=0.45+0.55*np.abs(n@light)
    return np.clip(np.array(base)[None,:]*k[:,None],0,1)
def draw(ax, parts, elev=22, azim=-58):
    allp=np.concatenate([p[0].reshape(-1,3) for p in parts])
    for tris,col in parts:
        pc=Poly3DCollection(tris, facecolors=shade(tris,col), edgecolors='none', linewidths=0); ax.add_collection3d(pc)
    mn,mx=allp.min(0),allp.max(0); c=(mn+mx)/2; r=(mx-mn).max()/2
    ax.set_xlim(c[0]-r,c[0]+r); ax.set_ylim(c[1]-r,c[1]+r); ax.set_zlim(c[2]-r,c[2]+r)
    ax.set_box_aspect((1,1,1)); ax.view_init(elev,azim); ax.axis('off')
