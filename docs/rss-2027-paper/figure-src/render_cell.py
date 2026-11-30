"""Render the cell once and cache it: the printed V12 frame (gantry STL) plus the shared
camera-profiler head, coloured by part from its assembly file.
Sources: hardware/gantry_station_v12/03_REFERENCE/ASSEMBLY_NOT_FOR_PRINT.stl,
hardware/inspection_head_v2/03_REFERENCE/SHARED_HEAD_ASSEMBLY.glb (baked geometry, metres)."""
import sys, os, json, numpy as np
REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../.."))
sys.path.insert(0, REPO + "/docs/preliminary-report")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from stl import load
from glb import load_glb
from render3d import render
OUT = sys.argv[1]
AZ = float(sys.argv[2]) if len(sys.argv) > 2 else -62; EL = float(sys.argv[3]) if len(sys.argv) > 3 else 24
# one colour per kind of part
FRAME = (0.78, 0.80, 0.82)   # existing printed frame
HEAD = (0.36, 0.52, 0.70)    # new shared printed head (all six printed parts)
CAMERA = (0.16, 0.17, 0.19)  # C920 webcam
SCANNER = (0.40, 0.44, 0.49) # profiler envelope
METAL = (0.62, 0.64, 0.66)   # bolts, nuts, washers, dowels
BELT = (0.20, 0.20, 0.21); PAD = (0.96, 0.96, 0.93)
parts, cols = [], []
def add(t, c): parts.append(t); cols.append(np.tile(np.array(c, float), (len(t), 1)))
add(load(REPO + "/hardware/gantry_station_v12/03_REFERENCE/ASSEMBLY_NOT_FOR_PRINT.stl"), FRAME)
for name, t in load_glb(REPO + "/hardware/inspection_head_v2/03_REFERENCE/SHARED_HEAD_ASSEMBLY.glb").items():
    if name.startswith("EXISTING_"): continue          # already in the frame model
    if name.startswith("C920_REFERENCE"): c = CAMERA
    elif name.startswith("SCANNER_ENVELOPE"): c = SCANNER
    elif name.startswith("HARDWARE_"): c = METAL
    else: c = HEAD
    add(t, c)
def box(x0, x1, y0, y1, z0, z1):
    v = np.array([[x, y, z] for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)])
    q = [(0,1,3,2),(4,5,7,6),(0,1,5,4),(2,3,7,6),(0,2,6,4),(1,3,7,5)]
    return np.array([[v[a], v[b], v[c_]] for a, b, c_, d in q for (a, b, c_) in [(a, b, c_), (a, c_, d)]], float)
add(box(-80, 80, -330, 330, 60, 80), BELT)
add(box(-11, 11, -150, -108, 80, 95), PAD)
img, to_px = render(np.concatenate(parts), np.concatenate(cols), azim=AZ, elev=EL, px_per_mm=3.2)
pts = {"camera": (0, -150, 470), "lens": (0, -149, 435), "scanner": (30, 150, 560), "laser_exit": (0, 55, 495),
       "laser_a": (-75, 55, 80), "laser_b": (75, 55, 80), "pad": (0, -129, 95), "belt": (60, -300, 80),
       "head": (60, -20, 518), "cam_a": (-70, -149, 80), "cam_b": (70, -149, 80)}
np.save(OUT, img)
json.dump({k: [float(a) for a in to_px(v)] for k, v in pts.items()}, open(OUT.replace(".npy", ".json"), "w"))
print(img.shape)
