"""Anomaly score by material for the PatchCore of each version (all four, and v3 vs v4) on the same 35 cm surfaces.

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


def panel(ax, surfaces, key, threshold, title, seen_status=None, recall_label_right=False, in_bank=None, threshold_label='current threshold'):
    rng = np.random.default_rng(3)
    for x, (material, _) in enumerate(MATERIALS):
        for s in [s for s in surfaces if s['material'] == material]:
            dx = rng.uniform(-0.17, 0.17)
            if s['condition'] == 'damaged':
                ax.scatter(x + dx, s[key], marker='D', s=95, color=RED, edgecolor='white', linewidth=1.5, zorder=4)
            else:
                hollow = s[in_bank] if in_bank else (seen_status is not None and s['v4_status'] == seen_status)
                ax.scatter(x + dx, s[key], s=60, zorder=3, linewidth=1.6 if hollow else 1.2,
                           facecolor='white' if hollow else GREY, edgecolor=GREY if hollow else 'white')
    damaged = min(s[key] for s in surfaces if s['condition'] == 'damaged')
    ax.axhspan(threshold, 4, color=RED, alpha=0.06, lw=0, zorder=0)
    ax.axhline(threshold, color=INK, ls=(0, (5, 3)), lw=1.6, zorder=2)
    ax.axhline(damaged, color=RED, ls=(0, (1, 2)), lw=1.8, zorder=2)
    keys = [plt.Line2D([], [], color=INK, ls=(0, (5, 3)), lw=1.6, label=f'{threshold_label} {threshold:.2f}'),
            plt.Line2D([], [], color=RED, ls=(0, (1, 2)), lw=1.8, label=f'recall-first {damaged:.2f}')]
    key = ax.legend(handles=keys, loc='upper left', fontsize=10.5, frameon=True, handlelength=2.6, borderpad=0.5)
    key.get_frame().set(facecolor='white', edgecolor='#d0d4da', alpha=0.95)
    for text, color in zip(key.get_texts(), (INK, RED)):
        text.set_color(color)
    ax.set_title(title, loc='left', fontsize=13, color=INK, pad=10)
    ax.set_xticks(range(len(MATERIALS)), [label for _, label in MATERIALS], fontsize=11, color=INK)
    ax.set_xlim(-0.55, len(MATERIALS) - 0.45)
    for side in ('top', 'right'):
        ax.spines[side].set_visible(False)
    for side in ('left', 'bottom'):
        ax.spines[side].set_color(MUTED)
    ax.tick_params(colors=MUTED)
    ax.grid(axis='y', color='#e6e8eb', lw=0.8, zorder=0)


def all_versions():
    data = json.loads((ROOT / 'results/patchcore_comparison/scores_35cm_all_versions.json').read_text())
    surfaces, versions = data['surfaces'], data['versions']
    titles = {'synthetic_baseline': '(a) Synthetic baseline: memory bank synthetic only',
              'reviewed_v2': '(b) Reviewed-v2: memory bank batch 1',
              'v3': '(c) v3: memory bank batches 1–2', 'v4': '(d) v4: memory bank batches 1–3'}
    fig, axes = plt.subplots(2, 2, figsize=(11, 9.2), sharey=True)
    for ax, (name, title) in zip(axes.flat, titles.items()):
        v = versions[name]
        label = 'operating threshold' if v['operating_threshold'] != v['stored_threshold'] else 'threshold'
        panel(ax, surfaces, name, v['operating_threshold'], title, in_bank=f'{name}_in_bank',
              recall_label_right=True, threshold_label=label)
    lo = min(s[n] for s in surfaces for n in titles) - 0.1
    hi = max(s[n] for s in surfaces for n in titles) + 0.15
    axes[0, 0].set_ylim(lo, hi)
    for ax in axes[:, 0]:
        ax.set_ylabel('Anomaly score', fontsize=12, color=INK)
    fig.legend(handles=legend_handles(), loc='lower center', ncol=3, frameon=False, fontsize=10.5, bbox_to_anchor=(0.5, -0.005))
    fig.tight_layout(rect=(0, 0.045, 1, 1), h_pad=2.2)
    out = ROOT / 'results/patchcore_comparison/score_by_material_all_versions'
    fig.savefig(str(out) + '.png', dpi=300)
    fig.savefig(str(out) + '.svg')
    print(out.with_suffix('.png'))


def legend_handles():
    return [plt.Line2D([], [], marker='o', ls='', markersize=8, markerfacecolor=GREY, markeredgecolor='white', label='undamaged, not in memory bank'),
            plt.Line2D([], [], marker='o', ls='', markersize=8, markerfacecolor='white', markeredgecolor=GREY, markeredgewidth=1.6, label='undamaged, in memory bank (in-sample)'),
            plt.Line2D([], [], marker='D', ls='', markersize=8, markerfacecolor=RED, markeredgecolor='white', label='scratched (never in any bank)')]


def main():
    all_versions()
    data = json.loads((ROOT / 'results/patchcore_comparison/scores_35cm_v3_v4.json').read_text())
    surfaces = data['surfaces']
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.9), sharey=True)
    panel(axes[0], surfaces, 'v3', data['v3_threshold'], '(a) v3 PatchCore: memory bank batches 1–2')
    panel(axes[1], surfaces, 'v4', data['v4_threshold'], '(b) v4 PatchCore: memory bank batches 1–3', 'in v4 memory bank', recall_label_right=True)
    axes[0].set_ylabel('Anomaly score', fontsize=12, color=INK)
    axes[0].set_ylim(1.4, 3.35)
    handles = legend_handles()
    fig.legend(handles=handles, loc='lower center', ncol=3, frameon=False, fontsize=10.5, bbox_to_anchor=(0.5, -0.01))
    fig.tight_layout(rect=(0, 0.07, 1, 1))
    out = ROOT / 'results/patchcore_comparison/score_by_material_v3_v4'
    fig.savefig(str(out) + '.png', dpi=300)
    fig.savefig(str(out) + '.svg')
    print(out.with_suffix('.png'))


if __name__ == '__main__':
    main()
