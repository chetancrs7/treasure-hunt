"""Measure how the search grows as treasures, traps and rewards are added."""

from __future__ import annotations

import random
import statistics
import sys
from dataclasses import dataclass
from pathlib import Path

PROJECT_FOLDER = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_FOLDER))

from hunt.map_style import BORDER_COLOUR, MUTED_TEXT_COLOUR, ROUTE_COLOUR, TEXT_COLOUR
from hunt.search import Algorithm, count_possible_states, find_route
from hunt.world import COLUMN_COUNT, ROW_COUNT, Cell, Tile, World

OUTPUT_FOLDER = PROJECT_FOLDER / "output"
MAP_COUNT = 15
RANDOM_SEED = 3206
IMAGE_DPI = 200

TREASURE_COUNTS = range(1, 9)
EFFECT_COUNTS = range(0, 13, 2)
DEFAULT_TREASURE_COUNT = 4
DEFAULT_EFFECT_COUNT = 7

FIXED_TILES = (*[Tile.OBSTACLE] * 9, *[Tile.TRAP_3] * 2, Tile.TRAP_4)
EFFECT_ORDER = (Tile.REWARD_1, Tile.TRAP_2, Tile.REWARD_2, Tile.TRAP_1)
ALGORITHM_COLOURS = {Algorithm.UNIFORM_COST: "#c2410c", Algorithm.A_STAR: ROUTE_COLOUR}


@dataclass(frozen=True)
class Measurement:
    item_count: int
    possible_states: float
    explored_counts: dict[Algorithm, float]
    runtimes_ms: dict[Algorithm, float]


def build_scaling_world(
    shuffled_cells: list[Cell], treasure_count: int, effect_count: int
) -> World:
    """Place tiles in a fixed order, so a larger map keeps every tile of a smaller one."""
    tiles = {
        (column, row): Tile.EMPTY for column in range(COLUMN_COUNT) for row in range(ROW_COUNT)
    }
    treasure_start = len(FIXED_TILES)
    tiles.update(zip(shuffled_cells, FIXED_TILES))
    for cell in shuffled_cells[treasure_start : treasure_start + treasure_count]:
        tiles[cell] = Tile.TREASURE
    for index in range(effect_count):
        tiles[shuffled_cells[-1 - index]] = EFFECT_ORDER[index % len(EFFECT_ORDER)]
    return World(tiles)


def measure_growth(cases: dict[int, tuple[int, int]]) -> list[Measurement]:
    """Return median results for each case, using the same set of maps throughout."""
    random_source = random.Random(RANDOM_SEED)
    cells = [
        (column, row) for column in range(COLUMN_COUNT) for row in range(ROW_COUNT)
        if (column, row) != (0, 0)
    ]
    results = {(item, algorithm): [] for item in cases for algorithm in ALGORITHM_COLOURS}
    limits = {item: 0 for item in cases}
    solved_map_count = 0
    while solved_map_count < MAP_COUNT:
        random_source.shuffle(cells)
        worlds = {item: build_scaling_world(cells, *counts) for item, counts in cases.items()}
        a_star_results = {item: find_route(world) for item, world in worlds.items()}
        if not all(result.is_solved for result in a_star_results.values()):
            continue
        solved_map_count += 1
        for item, world in worlds.items():
            limits[item] = count_possible_states(world)
            results[item, Algorithm.A_STAR].append(a_star_results[item])
            results[item, Algorithm.UNIFORM_COST].append(
                find_route(world, Algorithm.UNIFORM_COST)
            )

    return [
        Measurement(
            item_count=item,
            possible_states=limits[item],
            explored_counts={
                algorithm: statistics.median(
                    result.explored_count for result in results[item, algorithm]
                )
                for algorithm in ALGORITHM_COLOURS
            },
            runtimes_ms={
                algorithm: statistics.median(
                    result.runtime_ms for result in results[item, algorithm]
                )
                for algorithm in ALGORITHM_COLOURS
            },
        )
        for item in cases
    ]


def get_growth_per_item(measurements: list[Measurement], algorithm: Algorithm) -> float:
    """Return the average factor by which one extra item multiplies the explored states."""
    first, last = measurements[0], measurements[-1]
    total_growth = last.explored_counts[algorithm] / first.explored_counts[algorithm]
    return total_growth ** (1 / (last.item_count - first.item_count))


def format_measurements(item_name: str, measurements: list[Measurement]) -> str:
    headers = [
        item_name, "Possible states (S)", "Uniform-cost explored", "A* explored",
        "Uniform-cost time (ms)", "A* time (ms)",
    ]
    lines = [headers, ["---"] * len(headers)]
    for item in measurements:
        lines.append(
            [
                str(item.item_count),
                f"{item.possible_states:,}",
                f"{item.explored_counts[Algorithm.UNIFORM_COST]:,.0f}",
                f"{item.explored_counts[Algorithm.A_STAR]:,.0f}",
                f"{item.runtimes_ms[Algorithm.UNIFORM_COST]:.1f}",
                f"{item.runtimes_ms[Algorithm.A_STAR]:.1f}",
            ]
        )
    table = "\n".join("| " + " | ".join(line) + " |" for line in lines)
    uniform_growth = get_growth_per_item(measurements, Algorithm.UNIFORM_COST)
    a_star_growth = get_growth_per_item(measurements, Algorithm.A_STAR)
    return (
        f"{table}\n\nAverage growth for each one added: uniform-cost {uniform_growth:.2f}x, "
        f"A* {a_star_growth:.2f}x. The limit S doubles each time."
    )


def save_chart(panels: dict[str, list[Measurement]]) -> bool:
    try:
        import matplotlib

        matplotlib.use("Agg")
        from matplotlib import pyplot
        from matplotlib.ticker import FuncFormatter
    except ImportError:
        return False

    figure, all_axes = pyplot.subplots(1, len(panels), figsize=(9.5, 4.2), sharey=True)
    for axes, (item_name, measurements) in zip(all_axes, panels.items()):
        item_counts = [item.item_count for item in measurements]
        lines = [("Possible states (S)", MUTED_TEXT_COLOUR, "--",
                  [item.possible_states for item in measurements])]
        for algorithm, colour in ALGORITHM_COLOURS.items():
            explored_counts = [item.explored_counts[algorithm] for item in measurements]
            lines.append((f"{algorithm.value} explored", colour, "-", explored_counts))
        for label, colour, line_style, values in lines:
            axes.plot(
                item_counts, values, color=colour, linestyle=line_style, linewidth=2,
                marker="o" if line_style == "-" else None, markersize=6, label=label,
            )
        axes.set_yscale("log")
        axes.set_xticks(item_counts)
        axes.set_xlabel(item_name, color=TEXT_COLOUR)
        axes.yaxis.set_major_formatter(FuncFormatter(lambda value, _position: f"{value:,.0f}"))
        axes.grid(axis="y", color=BORDER_COLOUR, alpha=0.4, linewidth=0.8)
        axes.set_axisbelow(True)
        axes.tick_params(which="both", colors=MUTED_TEXT_COLOUR, length=0)
        axes.spines[["top", "right", "left"]].set_visible(False)
        axes.spines["bottom"].set_color(BORDER_COLOUR)
    all_axes[0].set_ylabel("States (log scale)", color=TEXT_COLOUR)
    handles, labels = all_axes[0].get_legend_handles_labels()
    figure.legend(handles, labels, loc="upper center", ncol=len(labels), frameon=False)
    figure.tight_layout(rect=(0, 0, 1, 0.93))
    figure.savefig(OUTPUT_FOLDER / "scaling_chart.png", dpi=IMAGE_DPI)
    pyplot.close(figure)
    return True


def main() -> None:
    treasure_growth = measure_growth(
        {count: (count, DEFAULT_EFFECT_COUNT) for count in TREASURE_COUNTS}
    )
    effect_growth = measure_growth(
        {count: (DEFAULT_TREASURE_COUNT, count) for count in EFFECT_COUNTS}
    )
    text = "\n\n".join(
        [
            "# How the search scales",
            f"Each row is the median of {MAP_COUNT} random maps (seed {RANDOM_SEED}). The same "
            "maps are used in every row, with items added one group at a time. Every map has "
            f"{COLUMN_COUNT} x {ROW_COUNT} cells, 9 obstacles, 2 Trap 3 cells and 1 Trap 4 cell.",
            f"## More treasures, with {DEFAULT_EFFECT_COUNT} traps and rewards",
            format_measurements("Treasures", treasure_growth),
            f"## More traps and rewards, with {DEFAULT_TREASURE_COUNT} treasures",
            "These are the traps and rewards that change a multiplier: "
            "Trap 1, Trap 2, Reward 1 and Reward 2.",
            format_measurements("Traps and rewards", effect_growth),
        ]
    )
    OUTPUT_FOLDER.mkdir(exist_ok=True)
    (OUTPUT_FOLDER / "scaling_results.md").write_text(text + "\n", encoding="utf-8")
    print(text)

    is_chart_saved = save_chart(
        {"Treasures": treasure_growth, "Traps and rewards": effect_growth}
    )
    print(f"\nSaved the results to {OUTPUT_FOLDER}")
    if not is_chart_saved:
        print("The chart was skipped because it needs matplotlib.")


if __name__ == "__main__":
    main()
