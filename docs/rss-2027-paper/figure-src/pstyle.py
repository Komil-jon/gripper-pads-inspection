"""One style for every figure in the paper.

Type: Times at 8 pt (IEEEtran body is 10 pt; captions 8 pt), ticks 7 pt.
Colour carries one meaning throughout:
  NAVY   the built system and measurements      GREY  intact pads / baselines
  RED    damage, the "damaged" band, failures   GREEN the target / the "pass" band
  AMBER  the "check" band                        PLUM  hypotheses (Fig. 1 only)
  ROUNDS training batches, light to dark
"""
import matplotlib.pyplot as plt
COL, FULL = 3.45, 7.0
INK = "#1E2A35"; MUTED = "#5C6873"; LEADER = "#8A949D"; GRID = "#E4E7EA"
NAVY = "#1B3A5C"; BLUE = "#3D6E9E"; PALE = "#EAF0F6"
RED = "#B3261E"; RED_T = "#F7E4E2"; GREEN = "#2E7D4F"; GREEN_T = "#E3EFE7"
GREY = "#9AA3AB"; AMBER = "#C98A1A"; AMBER_T = "#FBF0DC"; PLUM = "#6A4C93"
ROUNDS = ["#C9D3DD", "#94AAC0", "#5A7FA6", "#1B3A5C"]
ROUND_NAMES = ["renders", "+ batch 1", "+ batch 2", "+ batch 3"]

def apply():
    plt.rcParams.update({
        "font.family": "serif", "font.serif": ["Times New Roman", "STIXGeneral"], "mathtext.fontset": "stix",
        "font.size": 8, "axes.titlesize": 8, "axes.labelsize": 8, "xtick.labelsize": 7, "ytick.labelsize": 7,
        "legend.fontsize": 7, "text.color": INK, "axes.labelcolor": INK, "axes.edgecolor": MUTED,
        "xtick.color": MUTED, "ytick.color": MUTED, "xtick.labelcolor": INK, "ytick.labelcolor": INK,
        "axes.linewidth": 0.6, "xtick.major.width": 0.6, "ytick.major.width": 0.6,
        "xtick.major.size": 2.5, "ytick.major.size": 2.5, "axes.spines.top": False, "axes.spines.right": False,
        "savefig.dpi": 600, "savefig.facecolor": "white", "legend.frameon": False, "legend.handletextpad": 0.4,
    })

def tag(fig, x, y, letter, text=""):
    """Panel label in figure coordinates: bold (a) and a plain title, same everywhere."""
    t = fig.text(x, y, f"({letter})", fontsize=8, weight="bold", va="baseline", ha="left")
    if text:
        fig.canvas.draw()
        bb = t.get_window_extent().transformed(fig.transFigure.inverted())
        fig.text(bb.x1 + 0.008 * (3.45 / fig.get_figwidth()), y, text, fontsize=8, va="baseline", ha="left")

def frame_image(ax, color=GRID, lw=0.6):
    ax.set_xticks([]); ax.set_yticks([])
    for sp in ax.spines.values():
        sp.set_visible(True); sp.set_color(color); sp.set_linewidth(lw)
