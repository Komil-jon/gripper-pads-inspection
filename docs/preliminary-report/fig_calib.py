"""Conveyor calibration by linear regression. Each run timed the belt over a
fixed 155 mm at a set pulse rate f. Model: t = (d k)/f + t0, so the slope gives
k (pulses per mm) and the intercept t0 collects fixed time losses (command
delay and acceleration/deceleration ramps)."""
import sys, os, json, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from figstyle import apply, INK, MUTED, NAVY, BLUE, RED, CM, ax_title
apply()
OUT = sys.argv[1]
f = np.array([80,100,120,140,160,180,200,220,100,120,140,160,180,182,182,182,200,200,220,240.])
t = np.array([70.52,56.21,47.15,40.63,35.39,31.57,28.20,25.45,56.78,47.33,40.12,35.16,31.32,31.20,31.01,30.85,28.45,28.29,25.93,23.67])
d = 155.0
X = np.c_[1 / f, np.ones_like(f)]
beta, *_ = np.linalg.lstsq(X, t, rcond=None)
res = t - X @ beta; n, p = X.shape
s2 = res @ res / (n - p); cov = s2 * np.linalg.inv(X.T @ X); se = np.sqrt(np.diag(cov))
k = beta[0] / d; k_se = se[0] / d; t0, t0_se = beta[1], se[1]
r2 = 1 - (res @ res) / ((t - t.mean()) @ (t - t.mean()))
f5 = 5.0 * k
out = dict(k=k, k_se=k_se, t0=t0, t0_se=t0_se, r2=r2, rms=float(np.sqrt(res @ res / n)), f_for_5=f5,
           max_abs_res=float(np.abs(res).max()), rel_res_pct=float(np.sqrt(np.mean((res / t) ** 2)) * 100))
print(json.dumps(out, indent=1))
fig, axs = plt.subplots(1, 2, figsize=(16 * CM, 6.6 * CM), gridspec_kw=dict(width_ratios=[1.25, 1]))
a, b = axs
xx = np.linspace(1 / 250, 1 / 75, 100)
a.plot(xx * 1000, beta[0] * xx + beta[1], color=NAVY, lw=1.3, label="least-squares fit")
a.scatter(1000 / f, t, s=18, color=BLUE, edgecolor="white", lw=0.5, zorder=3, label="20 runs")
a.set_xlabel("1 / pulse rate (ms per pulse)"); a.set_ylabel("Travel time over 155 mm (s)")
a.text(0.04, 0.96, f"k = {k:.2f} ± {k_se:.2f} pulses/mm\n$t_0$ = {t0:.2f} ± {t0_se:.2f} s\n$R^2$ = {r2:.4f}",
       transform=a.transAxes, va="top", fontsize=10, color=INK)
a.legend(frameon=False, loc="lower right"); ax_title(a, "a", "Calibration fit")
b.axhline(0, color=MUTED, lw=0.8)
b.scatter(f, res, s=18, color=BLUE, edgecolor="white", lw=0.5, zorder=3)
b.set_xlabel("Pulse rate (pulses/s)"); b.set_ylabel("Residual (s)")
lim = max(0.5, np.abs(res).max() * 1.3); b.set_ylim(-lim, lim); ax_title(b, "b", "Residuals")
for x in axs: x.spines[["top", "right"]].set_visible(False)
fig.tight_layout(w_pad=2.0); fig.savefig(OUT, dpi=300)
json.dump(out, open(os.path.splitext(OUT)[0] + ".json", "w"), indent=1)
