"""Draw the A* search flowchart for the report."""

from __future__ import annotations

import sys
from pathlib import Path

try:
    import matplotlib

    matplotlib.use("Agg")
    from matplotlib import pyplot
    from matplotlib.patches import FancyBboxPatch, Polygon
except ImportError:
    sys.exit("This tool needs matplotlib. Install it with: pip install -r requirements-dev.txt")

OUTPUT_FOLDER = Path(__file__).resolve().parents[1] / "output"
FIGURE_WIDTH = 7.4
FIGURE_HEIGHT = 6.7
IMAGE_DPI = 300
FONT_SIZE = 9.5

LINE_COLOUR = "#1f2328"
STEP_COLOUR = "#ffffff"
DECISION_COLOUR = "#dbe7ff"
END_COLOUR = "#e3e5e8"

END_COLUMN = 0.75
STATE_COLUMN = 2.95
MOVE_COLUMN = 5.75
RETURN_LINE = 7.2


class Shape:
    """A flowchart shape with connection points on its four sides."""

    def __init__(self, axes, kind: str, centre: tuple[float, float], size, text: str) -> None:
        centre_x, centre_y = centre
        width, height = size
        self.left = (centre_x - width / 2, centre_y)
        self.right = (centre_x + width / 2, centre_y)
        self.top = (centre_x, centre_y + height / 2)
        self.bottom = (centre_x, centre_y - height / 2)

        if kind == "decision":
            outline = Polygon(
                [self.left, self.top, self.right, self.bottom], facecolor=DECISION_COLOUR
            )
        else:
            corner_radius = height / 2 if kind == "end" else 0.04
            outline = FancyBboxPatch(
                (self.left[0], self.bottom[1]), width, height,
                boxstyle=f"round,pad=0,rounding_size={corner_radius}",
                facecolor=END_COLOUR if kind == "end" else STEP_COLOUR,
            )
        outline.set(edgecolor=LINE_COLOUR, linewidth=1.1, zorder=2)
        axes.add_patch(outline)
        axes.text(
            centre_x, centre_y, text, ha="center", va="center", fontsize=FONT_SIZE,
            color=LINE_COLOUR, linespacing=1.15, zorder=3,
        )


def connect(axes, *points: tuple[float, float], has_arrow: bool = True) -> None:
    """Draw a line through the points, ending in an arrowhead."""
    axes.plot(*zip(*points), color=LINE_COLOUR, linewidth=1.1, zorder=1, solid_joinstyle="miter")
    if has_arrow:
        axes.annotate(
            "", xy=points[-1], xytext=points[-2], zorder=1,
            arrowprops={
                "arrowstyle": "-|>", "color": LINE_COLOUR, "linewidth": 1.1,
                "shrinkA": 0, "shrinkB": 0, "mutation_scale": 11,
            },
        )


def add_answer(axes, position: tuple[float, float], text: str) -> None:
    axes.text(
        *position, text, ha="center", va="center", fontsize=FONT_SIZE, fontweight="bold",
        color=LINE_COLOUR, zorder=3,
    )


def draw_flowchart(axes) -> None:
    decision_size = (2.1, 0.86)
    move_decision_size = (2.3, 0.94)

    start = Shape(axes, "end", (STATE_COLUMN, 6.45), (1.0, 0.34), "Start")
    set_up = Shape(
        axes, "step", (STATE_COLUMN, 5.8), (2.3, 0.5),
        "Load the map and add the\nstart state to the queue",
    )
    queue_empty = Shape(
        axes, "decision", (STATE_COLUMN, 4.75), decision_size, "Is the queue\nempty?"
    )
    take_state = Shape(
        axes, "step", (STATE_COLUMN, 3.8), (2.1, 0.5), "Take out the state\nwith the lowest f"
    )
    already_explored = Shape(
        axes, "decision", (STATE_COLUMN, 2.85), decision_size, "Already\nexplored?"
    )
    mark_explored = Shape(
        axes, "step", (STATE_COLUMN, 1.97), (2.1, 0.36), "Mark it as explored"
    )
    goal_reached = Shape(
        axes, "decision", (STATE_COLUMN, 1.08), decision_size, "All treasures\ncollected?"
    )

    no_route = Shape(axes, "end", (END_COLUMN, 4.75), (1.25, 0.5), "Report that\nno route exists")
    rebuild_route = Shape(
        axes, "step", (END_COLUMN, 1.08), (1.35, 0.68), "Rebuild the route\nfrom the stored\nmoves"
    )
    show_route = Shape(axes, "end", (END_COLUMN, 0.3), (1.35, 0.34), "Show the route")

    another_move = Shape(
        axes, "decision", (MOVE_COLUMN, 4.75), move_decision_size, "Another legal\nmove to try?"
    )
    apply_move = Shape(
        axes, "step", (MOVE_COLUMN, 3.66), (2.3, 0.7),
        "Apply the move: Trap 3 push,\nenergy cost, then treasure,\ntrap or reward",
    )
    treasure_lost = Shape(
        axes, "decision", (MOVE_COLUMN, 2.66), move_decision_size, "Treasure lost\nto Trap 4?"
    )
    not_better = Shape(
        axes, "decision", (MOVE_COLUMN, 1.52), move_decision_size,
        "Explored, or reached\nas cheaply before?",
    )
    store_state = Shape(
        axes, "step", (MOVE_COLUMN, 0.48), (2.3, 0.5),
        "Store its cost and move,\nthen add it to the queue",
    )

    connect(axes, start.bottom, set_up.top)
    connect(axes, set_up.bottom, queue_empty.top)
    connect(axes, queue_empty.left, no_route.right)
    connect(axes, queue_empty.bottom, take_state.top)
    connect(axes, take_state.bottom, already_explored.top)
    connect(axes, already_explored.bottom, mark_explored.top)
    connect(axes, mark_explored.bottom, goal_reached.top)
    connect(axes, goal_reached.left, rebuild_route.right)
    connect(axes, rebuild_route.bottom, show_route.top)

    retry_line = STATE_COLUMN + 1.22
    connect(
        axes, already_explored.right, (retry_line, 2.85), (retry_line, 4.75), queue_empty.right
    )
    expand_line = STATE_COLUMN + 1.42
    connect(
        axes, goal_reached.right, (expand_line, 1.08), (expand_line, 4.75), another_move.left
    )

    next_state_height = 5.38
    connect(
        axes, another_move.top, (MOVE_COLUMN, next_state_height), (STATE_COLUMN, next_state_height)
    )
    connect(axes, another_move.bottom, apply_move.top)
    connect(axes, apply_move.bottom, treasure_lost.top)
    connect(axes, treasure_lost.bottom, not_better.top)
    connect(axes, not_better.bottom, store_state.top)

    connect(axes, treasure_lost.right, (RETURN_LINE, 2.66), has_arrow=False)
    connect(axes, not_better.right, (RETURN_LINE, 1.52), has_arrow=False)
    connect(axes, store_state.right, (RETURN_LINE, 0.48), (RETURN_LINE, 4.75), another_move.right)

    for position, text in (
        ((1.62, 4.87), "Yes"),
        ((3.14, 4.2), "No"),
        ((4.16, 2.72), "Yes"),
        ((3.14, 2.3), "No"),
        ((1.65, 1.2), "Yes"),
        ((4.12, 1.2), "No"),
        ((5.94, 5.28), "No"),
        ((5.97, 4.17), "Yes"),
        ((7.03, 2.78), "Yes"),
        ((5.94, 2.08), "No"),
        ((7.03, 1.64), "Yes"),
        ((5.94, 0.9), "No"),
    ):
        add_answer(axes, position, text)

    axes.text(
        FIGURE_WIDTH / 2, -0.14,
        "f = g + h, where g is the energy used so far and h is an estimate of the energy still "
        "needed\nthat is never too high.",
        ha="center", va="center", fontsize=FONT_SIZE, color=LINE_COLOUR, linespacing=1.2,
    )


def main() -> None:
    # Keep the text editable in the SVG file instead of turning it into shapes.
    matplotlib.rcParams["svg.fonttype"] = "none"
    matplotlib.rcParams["font.family"] = ["Arial", "DejaVu Sans"]
    OUTPUT_FOLDER.mkdir(exist_ok=True)

    figure = pyplot.figure(figsize=(FIGURE_WIDTH, FIGURE_HEIGHT + 0.4))
    axes = figure.add_axes((0, 0, 1, 1))
    axes.set_xlim(0, FIGURE_WIDTH)
    axes.set_ylim(-0.4, FIGURE_HEIGHT)
    axes.axis("off")
    draw_flowchart(axes)
    for file_name in ("search_flowchart.png", "search_flowchart.svg"):
        figure.savefig(OUTPUT_FOLDER / file_name, dpi=IMAGE_DPI)
    print(f"Saved the flowchart to {OUTPUT_FOLDER}")


if __name__ == "__main__":
    main()
