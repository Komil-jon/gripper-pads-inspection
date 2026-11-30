"""Render the cell (printed frame, belt, shared camera-profiler head) once and cache it.
Geometry: hardware/inspection_head_v2/03_REFERENCE/FULL_STATION_WITH_CAMERA_SCANNER_NOT_FOR_PRINT.stl,
with the frame separated using hardware/gantry_station_v12/03_REFERENCE/ASSEMBLY_NOT_FOR_PRINT.stl."""
import sys, os, json, numpy as np
REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../.."))
sys.path.insert(0, REPO + "/docs/preliminary-report")
from stl import load
from render3d import render
OUT = sys.argv[1]
full = load(REPO + "/hardware/inspection_head_v2/03_REFERENCE/FULL_STATION_WITH_CAMERA_SCANNER_NOT_FOR_PRINT.stl")
frame = load(REPO + "/hardware/gantry_station_v12/03_REFERENCE/ASSEMBLY_NOT_FOR_PRINT.stl")
fk = set(map(tuple, np.round(frame.mean(1), 1)))
c = full.mean(1)
inframe = np.array([tuple(r) in fk for r in np.round(c, 1)])
FRAME = np.array([0.74, 0.76, 0.78]); HEAD = np.array([0.80, 0.52, 0.24]); DARK = np.array([0.20, 0.21, 0.23])
SCAN = np.array([0.33, 0.36, 0.40]); BELT = np.array([0.17, 0.17, 0.18]); PAD = np.array([0.95, 0.95, 0.92])
cols = np.where(inframe[:, None], FRAME, HEAD)
scan = (~inframe) & (c[:, 1] > 40) & (c[:, 2] > 500) & (c[:, 0] > -36) & (c[:, 0] < 36)
cam = (~inframe) & (c[:, 1] < -100) & (c[:, 2] > 425) & (c[:, 2] < 470) & (np.abs(c[:, 0]) < 50)
cols[scan] = SCAN; cols[cam] = DARK
def box(x0, x1, y0, y1, z0, z1):
    v = np.array([[x, y, z] for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)])
    q = [(0,1,3,2),(4,5,7,6),(0,1,5,4),(2,3,7,6),(0,2,6,4),(1,3,7,5)]
    return np.array([[v[a], v[b], v[c_]] for a, b, c_, d in q for (a, b, c_) in [(a, b, c_), (a, c_, d)]], float)
belt = box(-80, 80, -330, 330, 60, 80); pad = box(-11, 11, -150, -108, 80, 95)
tris = np.concatenate([full, belt, pad]); cols = np.concatenate([cols, np.tile(BELT, (len(belt), 1)), np.tile(PAD, (len(pad), 1))])
AZ = float(sys.argv[2]) if len(sys.argv) > 2 else -62; EL = float(sys.argv[3]) if len(sys.argv) > 3 else 24
img, to_px = render(tris, cols, azim=AZ, elev=EL, px_per_mm=3.2)
pts = {"camera": (0, -129, 440), "lens": (0, -129, 422), "scanner": (30, 150, 560), "laser_exit": (0, 55, 495),
       "laser_a": (-75, 55, 80), "laser_b": (75, 55, 80), "pad": (0, -129, 95), "belt": (60, -300, 80),
       "frame": (200, -40, 250), "head": (60, -20, 525), "cam_a": (-70, -129, 80), "cam_b": (70, -129, 80)}
np.save(OUT, img)
json.dump({k: [float(a) for a in to_px(v)] for k, v in pts.items()}, open(OUT.replace(".npy", ".json"), "w"))
print(img.shape)
