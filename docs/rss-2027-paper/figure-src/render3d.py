"""Small orthographic z-buffer renderer for CAD triangles (no painter-order artefacts)."""
import numpy as np

def view_basis(azim_deg, elev_deg):
    az, el = np.deg2rad([azim_deg, elev_deg])
    eye = np.array([np.cos(el) * np.cos(az), np.cos(el) * np.sin(az), np.sin(el)])  # towards viewer
    up0 = np.array([0, 0, 1.0])
    right = np.cross(up0, eye); right /= np.linalg.norm(right)
    up = np.cross(eye, right)
    return right, up, eye

def render(tris, colors, azim, elev, px_per_mm, light=(-0.35, -0.55, 0.75), pad=6, ambient=0.55):
    """tris (n,3,3) mm; colors (n,3) in 0-1. Returns RGBA image and a function mapping 3D points to pixels."""
    right, up, eye = view_basis(azim, elev)
    v = tris.reshape(-1, 3)
    sx = v @ right; sy = v @ up; sz = v @ eye
    x0, y0 = sx.min(), sy.max()
    W = int(np.ceil((sx.max() - x0) * px_per_mm)) + 2 * pad
    H = int(np.ceil((y0 - sy.min()) * px_per_mm)) + 2 * pad
    X = ((sx - x0) * px_per_mm + pad).reshape(-1, 3); Y = ((y0 - sy) * px_per_mm + pad).reshape(-1, 3); Z = sz.reshape(-1, 3)
    n = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0]); ln = np.linalg.norm(n, axis=1, keepdims=True); ln[ln == 0] = 1; n /= ln
    L = np.array(light, float); L /= np.linalg.norm(L)
    facing = n @ eye
    nn = np.where(facing[:, None] < 0, -n, n)   # meshes may have mixed winding: light the visible side
    shade = ambient + (1 - ambient) * np.clip(nn @ L, 0, 1)
    col = np.clip(colors * shade[:, None], 0, 1)
    rgb = np.ones((H, W, 3)); depth = np.full((H, W), -np.inf); alpha = np.zeros((H, W))
    for i in range(len(tris)):
        xs, ys, zs = X[i], Y[i], Z[i]
        lx, hx = int(max(np.floor(xs.min()), 0)), int(min(np.ceil(xs.max()), W - 1))
        ly, hy = int(max(np.floor(ys.min()), 0)), int(min(np.ceil(ys.max()), H - 1))
        if hx < lx or hy < ly: continue
        (ax_, bx_, cx_), (ay, by, cy) = xs, ys
        den = (by - cy) * (ax_ - cx_) + (cx_ - bx_) * (ay - cy)
        if abs(den) < 1e-9: continue
        yy, xx = np.mgrid[ly:hy + 1, lx:hx + 1] + 0.5
        w0 = ((by - cy) * (xx - cx_) + (cx_ - bx_) * (yy - cy)) / den
        w1 = ((cy - ay) * (xx - cx_) + (ax_ - cx_) * (yy - cy)) / den
        w2 = 1 - w0 - w1
        inside = (w0 >= -1e-4) & (w1 >= -1e-4) & (w2 >= -1e-4)
        if not inside.any(): continue
        z = w0 * zs[0] + w1 * zs[1] + w2 * zs[2]
        dv = depth[ly:hy + 1, lx:hx + 1]
        hit = inside & (z > dv)
        dv[hit] = z[hit]
        rgb[ly:hy + 1, lx:hx + 1][hit] = col[i]
        alpha[ly:hy + 1, lx:hx + 1][hit] = 1
    def to_px(p):
        p = np.asarray(p, float)
        return ((p @ right - x0) * px_per_mm + pad, (y0 - p @ up) * px_per_mm + pad)
    return np.dstack([rgb, alpha]), to_px
