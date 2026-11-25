"""Anomaly score by material for two PatchCore versions on the same 35 cm surfaces.

Same surfaces and contact masks as the original report figure (v3 pipeline, input 768,
trusted on-pad surfaces); only the PatchCore memory bank differs. Hollow points are
surfaces that are inside that version's memory bank (in-sample), so their low scores are
not evidence. "Recall-first" = the highest threshold that still flags every scratched pad.
"""
import json
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
GREY, RED, INK, MUTED = '#7d838a', '#b8352f', '#1f2328', '#5b616b'
MATERIALS = [('PLA', 'PLA'), ('Grey resin', 'Grey\nresin'), ('Flexible 80A v2', 'Flexible\n80A'), ('Flexible 50A', 'Flexible\n50A')]


def panel(ax, surfaces, key, threshold, title, seen_status=None, recall_label_right=False):
    rng = np.random.default_rng(3)
    for x, (material, _) in enumerate(MATERIALS):
        for s in [s for s in surfaces if s['material'] == material]:
            dx = rng.uniform(-0.17, 0.17)
            if s['condition'] == 'damaged':
                ax.scatter(x + dx, s[key], marker='D', s=95, color=RED, edgecolor='white', linewidth=1.5, zorder=4)
            else:
                hollow = seen_status is not None and s['v4_status'] == seen_status
                ax.scatter(x + dx, s[key], s=60, zorder=3, linewidth=1.6 if hollow else 1.2,
                           facecolor='white' if hollow else GREY, edgecolor=GREY if hollow else 'white')
    damaged = min(s[key] for s in surfaces if s['condition'] == 'damaged')
    ax.axhspan(threshold, 4, color=RED, alpha=0.06, lw=0, zorder=0)
    ax.axhline(threshold, color=INK, ls=(0, (5, 3)), lw=1.6, zorder=2)
    ax.axhline(damaged, color=RED, ls=(0, (1, 2)), lw=1.8, zorder=2)
    backing = dict(facecolor='white', edgecolor='none', alpha=0.85, pad=1.5)
    ax.text(-0.5, threshold + 0.02, f'current threshold {threshold:.2f}', color=INK, fontsize=11, va='bottom', bbox=backing, zorder=5)
    x_label, align = (len(MATERIALS) - 0.5, 'right') if recall_label_right else (-0.5, 'left')
    ax.text(x_label, damaged + 0.015, f'recall-first {damaged:.2f}', color=RED, fontsize=11, va='bottom', ha=align, bbox=backing, zorder=5)
    ax.set_title(title, loc='left', fontsize=13, color=INK, pad=10)
    ax.set_xticks(range(len(MATERIALS)), [label for _, label in MATERIALS], fontsize=11, color=INK)
    ax.set_xlim(-0.55, len(MATERIALS) - 0.45)
    for side in ('top', 'right'):
        ax.spines[side].set_visible(False)
    for side in ('left', 'bottom'):
        ax.spines[side].set_color(MUTED)
    ax.tick_params(colors=MUTED)
    ax.grid(axis='y', color='#e6e8eb', lw=0.8, zorder=0)


def main():
    data = json.loads((ROOT / 'results/patchcore_comparison/scores_35cm_v3_v4.json').read_text())
    surfaces = data['surfaces']
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.9), sharey=True)
    panel(axes[0], surfaces, 'v3', data['v3_threshold'], '(a) v3 PatchCore: memory bank batches 1–2')
    panel(axes[1], surfaces, 'v4', data['v4_threshold'], '(b) v4 PatchCore: memory bank batches 1–3', 'in v4 memory bank', recall_label_right=True)
    axes[0].set_ylabel('Anomaly score', fontsize=12, color=INK)
    axes[0].set_ylim(1.4, 3.35)
    handles = [plt.Line2D([], [], marker='o', ls='', markersize=8, markerfacecolor=GREY, markeredgecolor='white', label='undamaged, not in memory bank'),
               plt.Line2D([], [], marker='o', ls='', markersize=8, markerfacecolor='white', markeredgecolor=GREY, markeredgewidth=1.6, label='undamaged, in memory bank (in-sample)'),
               plt.Line2D([], [], marker='D', ls='', markersize=8, markerfacecolor=RED, markeredgecolor='white', label='scratched (never in any bank)')]
    fig.legend(handles=handles, loc='lower center', ncol=3, frameon=False, fontsize=10.5, bbox_to_anchor=(0.5, -0.01))
    fig.tight_layout(rect=(0, 0.07, 1, 1))
    out = ROOT / 'results/patchcore_comparison/score_by_material_v3_v4'
    fig.savefig(str(out) + '.png', dpi=300)
    fig.savefig(str(out) + '.svg')
    print(out.with_suffix('.png'))


if __name__ == '__main__':
    main()
