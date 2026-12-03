"""Render a two-finger parallel-jaw gripper with the Robotiq Hand-E flat overmoulded fingertips
(assets/hand-e-flat-rubber-overmolded-fingertips(1).stl, the real fingertip CAD) gripping a
machined block. The gripper body, wrist and block are simplified boxes and cylinders, not CAD.
Gripper frame: Z up, fingers point down (-Z), jaws close along X. Saves an RGBA .npy and the
pixel positions of label anchors (.json)."""
import sys, os, json, numpy as np
REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../.."))
sys.path.insert(0, REPO + "/docs/preliminary-report")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from stl import load
from render3d import render
OUT = sys.argv[1]
AZ = float(sys.argv[2]) if len(sys.argv) > 2 else -58; EL = float(sys.argv[3]) if len(sys.argv) > 3 else 18

BODY = (0.32, 0.34, 0.37); WRIST = (0.55, 0.57, 0.60); FINGER = (0.70, 0.72, 0.75)
PAD = (0.79, 0.54, 0.10)          # contact face (overmoulded pad), AMBER of pstyle
PART = (0.80, 0.82, 0.85)         # machined aluminium block
parts, cols = [], []
def add(t, c):
    t = np.asarray(t, float); parts.append(t)
    cols.append(np.tile(np.array(c, float), (len(t), 1)) if np.ndim(c) == 1 else c)

def box(x0, x1, y0, y1, z0, z1):
    v = np.array([[x, y, z] for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)])
    q = [(0,1,3,2),(4,5,7,6),(0,1,5,4),(2,3,7,6),(0,2,6,4),(1,3,7,5)]
    return np.array([[v[a], v[b], v[c_]] for a, b, c_, d in q for (a, b, c_) in [(a, b, c_), (a, c_, d)]], float)

def cyl(r, z0, z1, n=48):
    a = np.linspace(0, 2 * np.pi, n + 1)
    p = np.c_[r * np.cos(a), r * np.sin(a)]
    t = []
    for i in range(n):
        A0, A1 = [*p[i], z0], [*p[i + 1], z0]; B0, B1 = [*p[i], z1], [*p[i + 1], z1]
        t += [[A0, A1, B1], [A0, B1, B0], [[0, 0, z0], A1, A0], [[0, 0, z1], B0, B1]]
    return np.array(t, float)

# fingertip mesh (metres): pad at x < 22 mm between z = 5 (contact side) and z = 14 mm;
# the arm rises to the mounting plate near x = 45 mm
tip = load(REPO + "/assets/hand-e-flat-rubber-overmolded-fingertips(1).stl") * 1000.0
cen = tip.mean(1)
tipcol = np.tile(np.array(FINGER), (len(tip), 1)); tipcol[cen[:, 0] < 21.5] = PAD
R = np.array([[0, 0, 1], [0, -1, 0], [1, 0, 0]], float)   # finger z -> +X (outward), finger x -> +Z (up)
HALF = 20.0                                                 # half-width of the gripped block
def finger(side):
    v = (tip - np.array([0, 0, 5.0])) @ R.T                 # contact face at X = 0, pad tip near Z = 0
    v = v + np.array([HALF, 0, 0])
    if side < 0: v = v * np.array([-1, -1, 1])              # rotate 180 deg about Z
    return v
add(finger(+1), tipcol); add(finger(-1), tipcol)
xp = finger(+1)[..., 0].max()                               # outer face of the finger plates
# jaw carriages, body, coupling and wrist (simplified)
for s in (+1, -1):
    add(box(*sorted([s * (HALF - 5), s * (xp + 4)]), -20, 20, 45, 56), WRIST)
add(box(-50, 50, -32, 32, 56, 112), BODY)
add(cyl(37.5, 112, 121), WRIST)
add(cyl(31.5, 121, 140), BODY)
add(box(-HALF, HALF, -15, 15, -26, 34), PART)              # machined block

img, to_px = render(np.concatenate(parts), np.concatenate(cols), azim=AZ, elev=EL, px_per_mm=9.0)
pts = {"wrist": (31.5, 0, 130), "body": (50, -10, 84), "finger": (HALF + 9, -12, 35), "pad": (HALF + 4, -12, 8),
       "part": (-8, -15, -16), "nr": (HALF + 14, 0, 8), "nl": (-HALF - 14, 0, 8)}
np.save(OUT, img)
json.dump({k: [float(a) for a in to_px(v)] for k, v in pts.items()}, open(OUT.replace(".npy", ".json"), "w"))
print(img.shape)
