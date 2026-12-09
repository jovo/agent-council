"""Draw the eight innovation branches as a row of badges and fill a paper's.

Usage: python taxonomy_badge.py OUT.svg WIDTH_IN ID [ID ...]
Each ID is a top-level id from ../taxonomy.md, 1 to 8, or a deeper leaf id,
whose first number picks the branch. The leaf itself goes in the report's text.
"""

import sys
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import FancyBboxPatch

BRANCHES = [
    "Problem",
    "Experience",
    "Model",
    "Training",
    "Inference",
    "Evaluation",
    "Implementation",
    "Theory",
]
RED, GRAY, LIGHT = "#C0392B", "#8C8C8C", "#D0D0D0"
FONT = Path.home() / "Library/Fonts/NewCMSans10-Bold.otf"


def main():
    out, width = sys.argv[1], float(sys.argv[2])
    hit = {int(x.split(".")[0]) for x in sys.argv[3:]}
    if FONT.exists():
        font_manager.fontManager.addfont(str(FONT))
        plt.rcParams["font.family"] = font_manager.FontProperties(
            fname=str(FONT)
        ).get_name()

    height, pad, gap = 0.22, 0.07, 0.06
    fig = plt.figure(figsize=(width, height))
    ax = fig.add_axes((0, 0, 1, 1))
    ax.set_xlim(0, width)
    ax.set_ylim(0, height)
    ax.axis("off")
    renderer = fig.canvas.get_renderer()
    texts, widths = [], []
    for k, name in enumerate(BRANCHES, start=1):
        on = k in hit
        t = ax.text(0, height / 2, name, fontsize=9, fontweight="bold", ha="left", va="center",
                    color="white" if on else GRAY)
        texts.append((t, on))
        widths.append(t.get_window_extent(renderer).width / fig.dpi)
    total = sum(widths) + 2 * pad * len(widths) + gap * (len(widths) - 1)
    x = (width - total) / 2
    for (t, on), w in zip(texts, widths):
        ax.add_patch(
            FancyBboxPatch(
                (x, 0.02),
                w + 2 * pad,
                height - 0.04,
                boxstyle=f"round,pad=0,rounding_size={(height - 0.04) / 2}",
                fc=RED if on else "white",
                ec=RED if on else LIGHT,
                lw=0.8,
                zorder=0,
            )
        )
        t.set_x(x + pad)
        x += w + 2 * pad + gap
    fig.savefig(out, bbox_inches="tight", pad_inches=0.01)


if __name__ == "__main__":
    main()
