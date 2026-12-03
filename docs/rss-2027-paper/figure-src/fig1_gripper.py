"""Fig. 1: the object of study. (a) A two-finger parallel-jaw gripper holding a hard machined
part, rendered with the real Robotiq Hand-E fingertip CAD (render_gripper.py; body, wrist and
part simplified). (b) A hand-scratched Flexible 80A pad from the 26 Nov station session as
photographed; (c) the same photograph with thin dark features enhanced (morphological black-hat,
9 px ellipse, top 7 % of the contact face shown in red). Data: data/field_tests/2026-11-26_cv_reviewed."""
import sys, os, json, subprocess, tempfile, numpy as np, cv2
REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../.."))
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from PIL import Image, ImageOps
from pstyle import *
apply()
OUT = sys.argv[1]
HERE = os.path.dirname(os.path.abspath(__file__))
D = REPO + "/data/field_tests/2026-11-26_cv_reviewed/"
STEM = "photo_09_A02"

cache = os.path.join(tempfile.gettempdir(), "rss_gripper.npy")
if not os.path.exists(cache):
    subprocess.run([sys.executable, HERE + "/render_gripper.py", cache, "-60", "16"], check=True)
rimg = np.load(cache); pts = json.load(open(cache.replace(".npy", ".json")))

# --- scratched pad: rotate so the long axis is vertical, crop around the pad ---
im = np.array(ImageOps.exif_transpose(Image.open(D + "images/" + STEM + ".jpg")).convert("RGB"))
body = (np.array(Image.open(D + "target_instances/" + STEM + ".png")) > 0).astype(np.uint8)
face = (np.array(Image.open(D + "contact_instances/" + STEM + ".png")) > 0).astype(np.uint8)
(cx, cy), (w, h), ang = cv2.minAreaRect(np.argwhere(face)[:, ::-1].astype(np.float32))
if w > h: ang += 90; w, h = h, w
M = cv2.getRotationMatrix2D((cx, cy), ang, 1.0)
rot = lambda a, f=cv2.INTER_LINEAR: cv2.warpAffine(a, M, (a.shape[1], a.shape[0]), flags=f)
im, body, face = rot(im), rot(body, cv2.INTER_NEAREST), rot(face, cv2.INTER_NEAREST)
ys, xs = np.nonzero(body); H2 = (ys.max() - ys.min()) * 0.56; W2 = H2 * 0.50
y0, y1, x0, x1 = int(cy - H2), int(cy + H2), int(cx - W2), int(cx + W2)
crop = im[y0:y1, x0:x1]; fm = face[y0:y1, x0:x1]
g = cv2.cvtColor(crop, cv2.COLOR_RGB2GRAY)
bh = cv2.morphologyEx(g, cv2.MORPH_BLACKHAT, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9))).astype(float)
inner = cv2.erode(fm, np.ones((15, 15), np.uint8)); bh *= inner
v = bh[inner > 0]; t = np.percentile(v, 93)
s = np.clip((bh - t) / (np.percentile(v, 99.5) - t), 0, 1)[..., None]
grey = np.dstack([g] * 3).astype(float) * 0.88
enh = (grey * (1 - s) + np.array([179, 38, 30.]) * s).astype(np.uint8)

FH = 1.95
fig = plt.figure(figsize=(COL, FH))
top = 0.885
# (a) render with labels
ax = fig.add_axes([0.0, 0.0, 0.50, top]); ax.imshow(rimg); ax.axis("off")
Hh, Ww = rimg.shape[:2]; ax.set_xlim(-0.03 * Ww, Ww * 1.62); ax.set_ylim(Hh * 1.01, -0.01 * Hh)
lab = [("wrist", "robot wrist"), ("body", "gripper body\n(simplified)"), ("finger", "finger"),
       ("pad", "pad"), ("part", "hard part")]
ty = {"wrist": 0.08, "body": 0.36, "finger": 0.60, "pad": 0.75, "part": 0.92}
for k, name in lab:
    px, py = pts[k]; tx = Ww * 1.17; yy = ty[k] * Hh
    ax.annotate(name, (px, py), (tx, yy), fontsize=6.6, va="center", ha="left", color=AMBER if k == "pad" else INK,
                weight="bold" if k == "pad" else "normal", linespacing=0.95,
                arrowprops=dict(arrowstyle="-", color=LEADER, lw=0.5, shrinkA=1, shrinkB=0))
    ax.plot(px, py, "o", ms=1.6, color=LEADER)
tag(fig, 0.0, top + 0.035, "a", "Two-finger gripper (render)")
# (b), (c) photo and enhanced
pw = 0.235
for i, (img, title) in enumerate([(crop, "b"), (enh, "c")]):
    bx = fig.add_axes([0.53 + i * (pw + 0.0), 0.0, pw, top]); bx.imshow(img, aspect="auto"); frame_image(bx, GRID if i == 0 else RED, 0.6)
tag(fig, 0.53, top + 0.035, "b", "Photo")
tag(fig, 0.53 + pw + 0.012, top + 0.035, "c", "Enhanced")
fig.savefig(OUT)
