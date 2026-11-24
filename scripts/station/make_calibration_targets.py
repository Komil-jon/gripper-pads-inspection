"""Print a sheet of X-corner calibration targets (A4, true scale).

Each target is a 2 x 2 checker whose centre is a sharp corner, which
pick_points.py refines to sub-pixel accuracy. Targets sit on a nominal grid and
carry an ID. The nominal spacing is NOT trusted: print at 100% ("actual size"),
glue to stiff flat card, check the 100 mm bar, and measure every target position
you use with a steel rule/caliper. The measured values are what go into the
calibration, never the nominal ones.
"""
import argparse
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

MM = 1 / 25.4


def chessboard(squares_x, squares_y, square_mm, output):
    """A4 landscape checkerboard for auto_calibrate.py (inner corners = squares - 1)."""
    width, height = 297, 210
    fig = plt.figure(figsize=(width * MM, height * MM))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, width); ax.set_ylim(height, 0); ax.axis('off')
    x0 = (width - squares_x * square_mm) / 2
    y0 = 12
    for r in range(squares_y):
        for c in range(squares_x):
            if (r + c) % 2 == 0:
                ax.add_patch(Rectangle((x0 + c * square_mm, y0 + r * square_mm), square_mm, square_mm, color='black', lw=0))
    y = y0 + squares_y * square_mm + 9
    ax.plot([x0, x0 + 100], [y, y], color='black', lw=0.8)
    for k in range(11):
        ax.plot([x0 + 10 * k] * 2, [y - (2.5 if k % 5 else 4), y], color='black', lw=0.5)
    ax.text(x0, y + 5, f'{squares_x} x {squares_y} squares of {square_mm:g} mm ({squares_x - 1} x {squares_y - 1} inner corners). '
            'Print at 100% / actual size, glue flat. Measure this bar (should be 100.0 mm) and pass it to auto_calibrate.py.', fontsize=6)
    fig.savefig(output)
    print(f'Checkerboard {squares_x}x{squares_y} squares, {square_mm:g} mm -> {output}')


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--chessboard', help='Make a checkerboard instead, e.g. 10x8 (squares)')
    parser.add_argument('--square-mm', type=float, default=18)
    parser.add_argument('--spacing-mm', type=float, default=30)
    parser.add_argument('--size-mm', type=float, default=8, help='Target square size (2 x 2 checker of this width)')
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.chessboard:
        sx, sy = (int(v) for v in args.chessboard.lower().split('x'))
        args.output.parent.mkdir(parents=True, exist_ok=True)
        return chessboard(sx, sy, args.square_mm, args.output)
    width, height, margin = 210, 297, 20
    fig = plt.figure(figsize=(width * MM, height * MM))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, width); ax.set_ylim(height, 0); ax.axis('off')
    half = args.size_mm / 2
    cols = int((width - 2 * margin) // args.spacing_mm) + 1
    rows = int((height - 2 * margin - 25) // args.spacing_mm) + 1
    for r in range(rows):
        for c in range(cols):
            x, y = margin + c * args.spacing_mm, margin + r * args.spacing_mm
            ax.add_patch(Rectangle((x - half, y - half), half, half, color='black', lw=0))
            ax.add_patch(Rectangle((x, y), half, half, color='black', lw=0))
            ax.add_patch(Rectangle((x - half, y - half), 2 * half, 2 * half, fill=False, lw=0.3, ec='#999'))
            ax.text(x + half + 0.8, y - half + 1.5, f'{chr(65 + r)}{c + 1}', fontsize=5)
    y = height - margin - 8
    ax.plot([margin, margin + 100], [y, y], color='black', lw=0.8)
    for k in range(11):
        ax.plot([margin + 10 * k] * 2, [y - (2.5 if k % 5 else 4), y], color='black', lw=0.5)
    ax.text(margin, y + 5, 'Check: this bar must measure 100.0 mm. Print at 100% / actual size. '
            f'Nominal target spacing {args.spacing_mm:g} mm — measure, do not assume.', fontsize=5.5)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(args.output)
    print(f'{rows * cols} targets ({rows} rows A..{chr(64 + rows)}, {cols} columns) written to {args.output}')


if __name__ == '__main__':
    main()
