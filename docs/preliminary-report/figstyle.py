"""Shared figure style so every figure reads as one set and is clearly distinct
matches the body text: Aptos at 10 pt (template minimum), black text,
bold panel letters, thin grey leader lines."""
import glob, os
import matplotlib.pyplot as plt
from matplotlib import font_manager
for _f in glob.glob("/Applications/Microsoft Word.app/Contents/Resources/DFonts/Aptos*.ttf"):
    font_manager.fontManager.addfont(_f)
INK = "#000000"; MUTED = "#5B6670"; LEADER = "#7A858F"
NAVY = "#0F4761"; BLUE = "#2D6FA3"; ORANGE = "#C2671C"; RED = "#C62828"; GREY = "#6B6B6B"
CM = 1 / 2.54

def apply():
    plt.rcParams.update({
        "font.family": "Aptos", "font.size": 10, "text.color": INK,
        "axes.labelcolor": INK, "axes.edgecolor": MUTED, "axes.titlesize": 10, "axes.labelsize": 10,
        "xtick.color": MUTED, "ytick.color": MUTED, "xtick.labelcolor": INK, "ytick.labelcolor": INK,
        "xtick.labelsize": 10, "ytick.labelsize": 10, "legend.fontsize": 10, "axes.linewidth": 0.8,
        "mathtext.fontset": "custom", "mathtext.rm": "Aptos", "mathtext.it": "Aptos:italic", "mathtext.bf": "Aptos:bold",
        "savefig.dpi": 300, "savefig.facecolor": "white",
    })

def panel_title(fig, x, y, letter, text):
    t = fig.text(x, y, letter, fontsize=10.5, weight="bold", color=INK, va="baseline")
    fig.canvas.draw()
    bb = t.get_window_extent().transformed(fig.transFigure.inverted())
    fig.text(bb.x1 + 0.006, y, text, fontsize=10.5, color=INK, va="baseline")

def ax_title(ax, letter, text):
    ax.set_title("", loc="left")
    t = ax.text(0, 1.0, f"({letter})", transform=ax.transAxes, fontsize=10.5, weight="bold", color=INK, va="bottom")
    ax.figure.canvas.draw()
    bb = t.get_window_extent().transformed(ax.transAxes.inverted())
    t.set_y(1.0 + 0.035); t.set_x(0)
    ax.text(bb.x1 + 0.02, 1.0 + 0.035, text, transform=ax.transAxes, fontsize=10.5, color=INK, va="bottom")
