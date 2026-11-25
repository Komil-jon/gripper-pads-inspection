"""Figure: how the station turns camera pixels into motor pulses (calibration + per-pad loop).

Numbers are read from the station configuration (outputs/studio/station.local.json) when
present, so the figure states the values actually used.
"""
import json
import math
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Polygon

ROOT = Path(__file__).resolve().parents[1]
INK, MUTED = '#1f2328', '#59606a'
CAL_FILL, CAL_EDGE = '#f7f0e4', '#a7824a'
RUN_FILL, RUN_EDGE = '#e9f1f9', '#3b6ea5'
OK_FILL, OK_EDGE = '#eaf5ec', '#3d8a52'


def config():
    path = ROOT / 'outputs/studio/station.local.json'
    c = json.loads(path.read_text()) if path.is_file() else {}
    cam, belt = c.get('camera', {}), c.get('conveyor', {})
    stop = (c.get('positioning') or {}).get('stop_line') or {}
    return {'err': cam.get('check_max_error_mm', 0.27), 'k': belt.get('pulses_per_mm', 147.29),
            'v': belt.get('position_speed_mm_s', 10.86), 'c': stop.get('clearance_mm', 2.0), 'tol': stop.get('tolerance_mm', 0.5)}


def box(ax, x, y, w, h, title, body, fill, edge, number=None):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle='round,pad=0.012,rounding_size=0.018', fc=fill, ec=edge, lw=1.4))
    label = f'{number}  {title}' if number else title
    ax.text(x + 0.012, y + h - 0.016, label, fontsize=10.5, fontweight='bold', color=INK, va='top')
    ax.text(x + 0.012, y + h - 0.052, body, fontsize=8.6, color=INK, va='top', linespacing=1.45)


def arrow(ax, start, end, color=MUTED, style='-|>', ls='-', rad=0.0, lw=1.4):
    ax.add_patch(FancyArrowPatch(start, end, arrowstyle=style, mutation_scale=13, color=color, lw=lw, ls=ls,
                                 connectionstyle=f'arc3,rad={rad}', shrinkA=2, shrinkB=2))


def main():
    p = config()
    vmax = 0.8 * 2000 / p['k']
    rate = p['v'] * p['k']
    fig = plt.figure(figsize=(14.5, 8.4))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.axis('off')

    ax.text(0.02, 0.965, 'A   Calibrate once per camera and mount', fontsize=13, fontweight='bold', color=CAL_EDGE)
    w, h, y = 0.198, 0.205, 0.715
    xs = [0.02, 0.265, 0.51, 0.755]
    box(ax, xs[0], y, w, h, 'Camera: pixels → millimetres',
        'Checkerboard (18 mm squares) on the belt,\n63 corners found automatically.\nHomography H maps image pixel (u, v)\nto belt position (s along travel, t across).\n'
        f'≈ 0.30 mm per pixel; independent check:\n{p["err"]:.2f} mm max on 31 unused corners', CAL_FILL, CAL_EDGE, 'A1')
    box(ax, xs[1], y, w, h, 'Belt: millimetres → pulses',
        'Send known pulse counts N; the camera\nmeasures each travel s through H.\n'
        f'k = ΣN / Σs = {p["k"]:.1f} pulses per mm\n(9 moves of 10–30 mm).\nIndependent ruler check on a pad:\n30.0 mm commanded, 30.0 mm measured', CAL_FILL, CAL_EDGE, 'A2')
    box(ax, xs[2], y, w, h, 'Stop line',
        'Click two marks across the belt;\nH gives the line position s_line.\n'
        f'Clearance c = {p["c"]:.1f} mm, tolerance ±{p["tol"]:.1f} mm,\nchosen so c > camera error\n+ tolerance + half the line tilt.', CAL_FILL, CAL_EDGE, 'A3')
    box(ax, xs[3], y, w, h, 'Speed limit',
        'The Arduino emits at most\n2000 pulses per second.\n'
        f'v_max = 0.8 × 2000 / k = {vmax:.1f} mm/s\nApproach speed {p["v"]:.1f} mm/s\n= {rate:.0f} pulses per second.', CAL_FILL, CAL_EDGE, 'A4')
    for a, b in zip(xs, xs[1:]):
        arrow(ax, (a + w + 0.012, y + h / 2), (b - 0.012, y + h / 2), CAL_EDGE)

    ax.text(0.02, 0.655, 'B   Every pad: camera-guided positioning', fontsize=13, fontweight='bold', color=RUN_EDGE)
    bw, bh, by = 0.152, 0.175, 0.445
    bx = [0.02, 0.215, 0.41, 0.605]
    box(ax, bx[0], by, bw, bh, 'Detect the pad',
        'Hold a camera frame.\nDetector: pad box.\nU-Net: body outline\n(every body pixel).', RUN_FILL, RUN_EDGE, 'B1')
    box(ax, bx[1], by, bw, bh, 'Locate its front edge',
        'Map body pixels\nthrough H to (s, t).\nLeading edge:\ns_lead = max s\nuses A1 (H)', RUN_FILL, RUN_EDGE, 'B2')
    box(ax, bx[2], by, bw, bh, 'Distance to target',
        'Target = s_line − c\n(stop just before\nthe line, not on it)\nd = target − s_lead\nuses A3 (s_line, c)', RUN_FILL, RUN_EDGE, 'B3')
    box(ax, bx[3], by, bw, bh, 'Distance → pulses',
        'N = ⌊d × k⌋, rounded\ndown: never overshoot\nfast if d > 5 mm,\nthen 2 mm/s steps\nuses A2 (k), A4 (speed)', RUN_FILL, RUN_EDGE, 'B4')
    for a, b in zip(bx, bx[1:]):
        arrow(ax, (a + bw + 0.012, by + bh / 2), (b - 0.012, by + bh / 2), RUN_EDGE)
    # move + check + done
    mx, my = 0.80, by  # B5
    box(ax, mx, my, 0.18, bh, 'Move', 'Arduino emits N pulses\nat v × k pulses/s and\nreports DONE; the belt\nmoves the pad.', RUN_FILL, RUN_EDGE, 'B5')
    arrow(ax, (bx[3] + bw + 0.012, by + bh / 2), (mx - 0.012, my + bh / 2), RUN_EDGE)
    cx, cy, dw, dh = 0.89, 0.27, 0.14, 0.11
    ax.add_patch(Polygon([(cx, cy + dh / 2), (cx + dw / 2, cy), (cx, cy - dh / 2), (cx - dw / 2, cy)], closed=True, fc=RUN_FILL, ec=RUN_EDGE, lw=1.4))
    ax.text(cx, cy + 0.012, 'New frame:', ha='center', fontsize=8.6, color=INK)
    ax.text(cx, cy - 0.016, f'|d| ≤ {p["tol"]:.1f} mm ?', ha='center', fontsize=9.5, fontweight='bold', color=INK)
    ax.text(cx - dw / 2 - 0.005, cy + dh / 2 - 0.01, 'B6', fontsize=10.5, fontweight='bold', color=INK, ha='right')
    arrow(ax, (mx + 0.09, my), (cx, cy + dh / 2), RUN_EDGE)
    box(ax, 0.60, 0.045, 0.38, 0.115, 'At the line', 'Record the camera stop error (signed: + past the target,\n− short) and the trial. Every 4th run: ruler check.',
        OK_FILL, OK_EDGE, 'B7')
    arrow(ax, (cx, cy - dh / 2), (cx, 0.16), OK_EDGE)
    ax.text(cx + 0.01, 0.185, 'yes', fontsize=9.5, color=OK_EDGE, fontweight='bold')
    arrow(ax, (cx - dw / 2, cy), (bx[2] + bw / 2, by), RUN_EDGE, rad=-0.25)
    ax.text(0.475, 0.405, 'no: correct again\n(re-measure d, small move;\nat most 8 corrections)', fontsize=9, color=RUN_EDGE, ha='right', va='top', linespacing=1.4)

    # worked example
    d = 60.0
    fast = d - 5
    n_fast = math.floor(fast * p['k'])
    ax.add_patch(FancyBboxPatch((0.02, 0.045), 0.54, 0.25, boxstyle='round,pad=0.012,rounding_size=0.018', fc='white', ec='#c9ced6', lw=1.1))
    ax.text(0.035, 0.278, 'Worked example: a pad whose front edge is 60 mm before the target', fontsize=10.5, fontweight='bold', color=INK, va='top')
    ax.text(0.035, 0.24,
            f'1. Fast approach to 5 mm before the target: 55 mm × {p["k"]:.1f} pulses/mm = {n_fast:,} pulses\n'
            f'    at {p["v"]:.1f} mm/s ({rate:.0f} pulses/s): about {fast / p["v"]:.1f} s plus acceleration.\n'
            f'2. Camera re-measures: say 4.6 mm left (belt slip, rounding).\n'
            f'3. Slow correction at 2 mm/s: 2 mm × {p["k"]:.1f} = {math.floor(2 * p["k"])} pulses; repeat while |d| > {p["tol"]:.1f} mm.\n'
            f'4. Within ±{p["tol"]:.1f} mm: stop and record the camera stop error.\n'
            'Pulses are always rounded down, so a move can stop short but never overshoot;\n'
            'the belt only runs forward, so an overshoot could not be corrected.',
            fontsize=8.9, color=INK, va='top', linespacing=1.55)

    out = ROOT / 'docs/integration/positioning_flow'
    fig.savefig(str(out) + '.png', dpi=220)
    fig.savefig(str(out) + '.svg')
    print(out.with_suffix('.png'))


if __name__ == '__main__':
    main()
