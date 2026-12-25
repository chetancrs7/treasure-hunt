"""Create the map image, the route images and the animated GIF for the report."""

from __future__ import annotations

import sys
from pathlib import Path

PROJECT_FOLDER = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_FOLDER))

try:
    import matplotlib

    matplotlib.use("Agg")
    from matplotlib import patheffects, pyplot
    from matplotlib.animation import FuncAnimation, PillowWriter
    from matplotlib.lines import Line2D
    from matplotlib.patches import Patch, Polygon
except ImportError:
    sys.exit("This tool needs matplotlib. Install it with: pip install -r requirements-dev.txt")

from hunt.map_style import (
    BORDER_COLOUR,
    LEGEND_ENTRIES,
    MUTED_TEXT_COLOUR,
    ROUTE_COLOUR,
    TEXT_COLOUR,
    get_cell_centre,
    get_cell_label,
    get_hex_corners,
    get_tile_colour,
)
from hunt.search import SearchResult, find_comparison_routes
from hunt.text_output import format_number
from hunt.world import World, load_world

OUTPUT_FOLDER = PROJECT_FOLDER / "output"
FIGURE_ROUTES = {
    "Least energy (A*)": "route_least_energy.png",
    "Fewest steps (A*)": "route_fewest_steps.png",
    "No traps, least energy (A*)": "route_no_traps.png",
}
IMAGE_DPI = 200
ANIMATION_DPI = 80
FRAMES_PER_SECOND = 2
FINAL_FRAME_COUNT = 6
PUSH_DASHES = (0, (2, 1.5))
WHITE_OUTLINE = [patheffects.withStroke(linewidth=3, foreground="white")]


def draw_map(axes, world: World) -> None:
    for cell, tile in world.tiles.items():
        centre_x, centre_y = get_cell_centre(cell, 1)
        axes.add_patch(
            Polygon(
                get_hex_corners((centre_x, centre_y), 0.95),
                facecolor=get_tile_colour(tile), edgecolor=BORDER_COLOUR,
            )
        )
        axes.text(
            centre_x, centre_y - 0.5, get_cell_label(world, cell), ha="center", va="center",
            fontsize=8.5, fontweight="bold", color=TEXT_COLOUR, zorder=5,
            path_effects=WHITE_OUTLINE,
        )
    axes.set_aspect("equal")
    axes.autoscale_view()
    axes.invert_yaxis()
    axes.axis("off")


class RoutePlot:
    """One map with a route that can be drawn one move at a time."""

    def __init__(self, axes, world: World, name: str, result: SearchResult) -> None:
        self.axes = axes
        self.result = result
        self.drawn_count = 0
        self.number_labels = {}
        draw_map(axes, world)
        axes.set_title(name, fontsize=13, fontweight="bold", color=TEXT_COLOUR, pad=22)
        self.totals_label = axes.text(
            0.5, 1.02, "", transform=axes.transAxes, ha="center", va="bottom", fontsize=10,
            color=MUTED_TEXT_COLOUR,
        )
        (self.marker,) = axes.plot(
            [], [], "o", markersize=9, color=ROUTE_COLOUR, markeredgecolor="white", zorder=6
        )
        self.draw_until(0)

    def draw_until(self, move_count: int) -> None:
        moves = self.result.moves
        while self.drawn_count < min(move_count, len(moves)):
            move = moves[self.drawn_count]
            self.drawn_count += 1
            points = [get_cell_centre(cell, 1) for cell in (move.from_cell, *move.path)]
            for index, (start, end) in enumerate(zip(points, points[1:])):
                self.axes.plot(
                    [start[0], end[0]], [start[1], end[1]], color=ROUTE_COLOUR, linewidth=2.2,
                    linestyle="-" if index == 0 else PUSH_DASHES, zorder=4,
                )
            self._add_number(move.to_cell)

        completed_moves = moves[: self.drawn_count]
        last_cell = completed_moves[-1].to_cell if completed_moves else moves[0].from_cell
        centre_x, centre_y = get_cell_centre(last_cell, 1)
        self.marker.set_data([centre_x], [centre_y])
        energy = format_number(sum(move.energy for move in completed_moves))
        steps = format_number(sum(move.steps for move in completed_moves))
        self.totals_label.set_text(
            f"{self.drawn_count} moves  |  energy {energy}  |  steps {steps}"
        )

    def _add_number(self, cell) -> None:
        if cell in self.number_labels:
            label = self.number_labels[cell]
            label.set_text(f"{label.get_text()},{self.drawn_count}")
            return
        centre_x, centre_y = get_cell_centre(cell, 1)
        self.number_labels[cell] = self.axes.text(
            centre_x, centre_y + 0.55, str(self.drawn_count), ha="center", va="center",
            fontsize=8.5, fontweight="bold", color=ROUTE_COLOUR, zorder=7,
            path_effects=WHITE_OUTLINE,
        )


def add_legend(figure, column_count: int, has_route: bool = True) -> None:
    handles = [
        Patch(facecolor=colour, edgecolor=BORDER_COLOUR, label=text)
        for colour, text in LEGEND_ENTRIES
    ]
    if has_route:
        for line_style, text in (("-", "Move (numbered)"), (PUSH_DASHES, "Push by Trap 3")):
            handles.append(
                Line2D(
                    [], [], color=ROUTE_COLOUR, linewidth=2.2, linestyle=line_style, label=text
                )
            )
    figure.legend(
        handles=handles, loc="lower center", ncol=column_count, frameon=False, fontsize=10,
        labelcolor=TEXT_COLOUR,
    )


def save_map_image(world: World) -> None:
    figure, axes = pyplot.subplots(figsize=(7.5, 5.4))
    figure.subplots_adjust(left=0.02, right=0.98, top=0.98, bottom=0.08)
    draw_map(axes, world)
    add_legend(figure, column_count=4, has_route=False)
    figure.savefig(OUTPUT_FOLDER / "world_map.png", dpi=IMAGE_DPI)
    pyplot.close(figure)


def save_route_images(world: World, routes: dict[str, SearchResult]) -> None:
    for name, file_name in FIGURE_ROUTES.items():
        figure, axes = pyplot.subplots(figsize=(7.5, 6.2))
        figure.subplots_adjust(left=0.02, right=0.98, top=0.89, bottom=0.12)
        RoutePlot(axes, world, name, routes[name]).draw_until(len(routes[name].moves))
        add_legend(figure, column_count=3)
        figure.savefig(OUTPUT_FOLDER / file_name, dpi=IMAGE_DPI)
        pyplot.close(figure)


def save_comparison(world: World, routes: dict[str, SearchResult]) -> None:
    figure, all_axes = pyplot.subplots(1, len(FIGURE_ROUTES), figsize=(15, 5.2))
    figure.subplots_adjust(left=0.01, right=0.99, top=0.86, bottom=0.08, wspace=0.03)
    plots = [
        RoutePlot(axes, world, name, routes[name]) for axes, name in zip(all_axes, FIGURE_ROUTES)
    ]
    add_legend(figure, column_count=6)
    longest_route = max(len(plot.result.moves) for plot in plots)

    def draw_frame(move_count: int) -> list:
        for plot in plots:
            plot.draw_until(move_count)
        return []

    frames = [*range(longest_route + 1), *[longest_route] * FINAL_FRAME_COUNT]
    animation = FuncAnimation(figure, draw_frame, frames=frames, init_func=lambda: [])
    animation.save(
        OUTPUT_FOLDER / "route_animation.gif",
        writer=PillowWriter(fps=FRAMES_PER_SECOND), dpi=ANIMATION_DPI,
    )
    figure.savefig(OUTPUT_FOLDER / "route_comparison.png", dpi=IMAGE_DPI)
    pyplot.close(figure)


def main() -> None:
    OUTPUT_FOLDER.mkdir(exist_ok=True)
    world = load_world()
    routes = find_comparison_routes(world)
    save_map_image(world)
    save_route_images(world, routes)
    save_comparison(world, routes)
    print(f"Saved the figures to {OUTPUT_FOLDER}")


if __name__ == "__main__":
    main()
