"""Shared figure style for the RSS paper: Times at 8 pt to match IEEEtran body text,
thin axes, one palette. Column width 3.45 in, full width 7.0 in."""
import matplotlib.pyplot as plt
COL, FULL = 3.45, 7.0
INK = "#1F2A33"; MUTED = "#5B6670"; LEADER = "#7A858F"; GRID = "#E3E6E9"
NAVY = "#0F4761"; BLUE = "#2D6FA3"; ORANGE = "#C2671C"; RED = "#B3261E"; GREEN = "#2E7D4F"; GREY = "#8A939B"
MAT = {"PLA": "#2D6FA3", "Grey resin": "#6B6B6B", "Flexible 80A": "#C2671C", "Flexible 50A": "#7B4FA0"}
VER = ["#B9C3CC", "#8FA7BC", "#4F7FA8", "#0F4761"]   # four training stages, light to dark

def apply():
    plt.rcParams.update({
        "font.family": "serif", "font.serif": ["Times New Roman", "STIXGeneral"], "mathtext.fontset": "stix",
        "font.size": 8, "axes.titlesize": 8, "axes.labelsize": 8, "xtick.labelsize": 7.5, "ytick.labelsize": 7.5,
        "legend.fontsize": 7.5, "text.color": INK, "axes.labelcolor": INK, "axes.edgecolor": MUTED,
        "xtick.color": MUTED, "ytick.color": MUTED, "xtick.labelcolor": INK, "ytick.labelcolor": INK,
        "axes.linewidth": 0.6, "xtick.major.width": 0.6, "ytick.major.width": 0.6,
        "xtick.major.size": 2.5, "ytick.major.size": 2.5, "axes.spines.top": False, "axes.spines.right": False,
        "savefig.dpi": 400, "savefig.facecolor": "white", "pdf.fonttype": 42, "legend.frameon": False,
    })

def tag(ax, letter, text="", x=0.0, y=1.02):
    ax.text(x, y, f"({letter})", transform=ax.transAxes, fontsize=8, weight="bold", va="bottom", ha="left")
    if text:
        ax.text(x + 0.085, y, text, transform=ax.transAxes, fontsize=8, va="bottom", ha="left")
