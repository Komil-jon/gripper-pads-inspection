import sys, numpy as np
from pathlib import Path
from PIL import Image
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
from scipy import ndimage as ndi
sys.path.insert(0, __import__("os").path.dirname(__import__("os").path.abspath(__file__)))
from figstyle import apply, ax_title
apply()
R = Path(sys.argv[1]); OUT = sys.argv[2]; SYN = sys.argv[3]; REAL = sys.argv[4]
def ov(ds, sid, ext, aspect):
    img = np.asarray(Image.open(R / f"data/{ds}/images/{sid}.{ext}").convert("RGB")).astype(float) / 255
    def m(name):
        a = np.asarray(Image.open(R / f"data/{ds}/{name}/{sid}.png"))
        if a.ndim == 3: a = a[..., 0]
        if a.shape != img.shape[:2]:
            a = np.asarray(Image.fromarray(a).resize((img.shape[1], img.shape[0]), Image.NEAREST))
        return a
    body, cont = m("target_instances"), m("contact_instances")
    out = img.copy()
    c = cont > 0; out[c] = out[c] * 0.5 + np.array([0.93, 0.45, 0.08]) * 0.5
    edge = np.zeros(body.shape, bool)
    for i in np.unique(body)[1:]:
        b = body == i; edge |= b & ~ndi.binary_erosion(b, iterations=max(2, img.shape[1] // 250))
    out[edge] = [0.10, 0.45, 0.85]
    ys, xs = np.where(body > 0); H, W = body.shape
    cy, cx = (ys.min() + ys.max()) / 2, (xs.min() + xs.max()) / 2
    h = max((ys.max() - ys.min()) * 1.15, (xs.max() - xs.min()) * 1.15 / aspect); w = h * aspect
    if w > W: w = W; h = w / aspect
    if h > H: h = H; w = h * aspect
    y0 = int(min(max(cy - h / 2, 0), H - h)); x0 = int(min(max(cx - w / 2, 0), W - w))
    return out[y0:y0 + int(h), x0:x0 + int(w)]
a = ov("synthetic_v1", SYN, "jpg", 4 / 3); b = ov("real_v2_reviewed", REAL, "jpg", 0.95)
CM = 1 / 2.54
FW, FH = 16.0, 8.9
fig = plt.figure(figsize=(FW * CM, FH * CM))
ph = 6.6                                   # printed panel height in cm (>= 6)
wa, wb = ph * 4 / 3, ph * 0.95
gap = (FW - wa - wb) / 3
for x0, w, im, (l, t) in [(gap, wa, a, ("a", "Synthetic render")), (2 * gap + wa, wb, b, ("b", "Real photograph"))]:
    ax = fig.add_axes([x0 / FW, 1.3 / FH, w / FW, ph / FH]); ax.imshow(im, aspect="auto"); ax_title(ax, l, t); ax.axis("off")
fig.legend(handles=[Patch(fc="none", ec=(0.10, 0.45, 0.85), lw=2, label="pad outline"), Patch(fc=(0.93, 0.45, 0.08), label="contact face")],
           loc="lower center", ncol=2, frameon=False, bbox_to_anchor=(0.5, 0.0))
fig.savefig(OUT, dpi=300)
