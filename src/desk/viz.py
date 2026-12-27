"""Simple pitch plots with plain matplotlib, on StatsBomb's 120 x 80 pitch."""

import matplotlib.pyplot as plt
from matplotlib.axes import Axes
from matplotlib.patches import Arc, Rectangle

PITCH_LENGTH = 120
PITCH_WIDTH = 80


def draw_pitch(ax: Axes) -> None:
    """Draw pitch lines. StatsBomb's y axis points down, so we flip it to match."""
    line = {"color": "grey", "linewidth": 1, "fill": False}
    ax.add_patch(Rectangle((0, 0), PITCH_LENGTH, PITCH_WIDTH, **line))
    ax.plot([60, 60], [0, PITCH_WIDTH], color="grey", linewidth=1)
    ax.add_patch(Arc((60, 40), 20, 20, color="grey"))
    for x in (0, PITCH_LENGTH - 18):  # penalty boxes
        ax.add_patch(Rectangle((x, 18), 18, 44, **line))
    for x in (0, PITCH_LENGTH - 6):  # six-yard boxes
        ax.add_patch(Rectangle((x, 30), 6, 20, **line))
    ax.set_xlim(-2, PITCH_LENGTH + 2)
    ax.set_ylim(PITCH_WIDTH + 2, -2)
    ax.set_aspect("equal")
    ax.axis("off")


def plot_passes(passes: list[dict], title: str, out_path: str) -> None:
    """Arrow for each pass: blue if completed, red if not. Saves a PNG."""
    fig, ax = plt.subplots(figsize=(12, 8))
    draw_pitch(ax)
    for p in passes:
        (x0, y0), (x1, y1) = p["location"], p["pass"]["end_location"]
        completed = "outcome" not in p["pass"]
        ax.annotate(
            "",
            xy=(x1, y1),
            xytext=(x0, y0),
            arrowprops={
                "arrowstyle": "->",
                "color": "tab:blue" if completed else "tab:red",
                "alpha": 0.5 if completed else 0.8,
                "linewidth": 1,
            },
        )
    ax.set_title(title)
    fig.savefig(out_path, dpi=100, bbox_inches="tight")
    plt.close(fig)
