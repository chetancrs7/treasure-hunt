"""Plain text output. Only ASCII is used so that it prints on any console."""

from __future__ import annotations

from collections.abc import Mapping, Sequence

from hunt.checker import CheckReport
from hunt.map_style import get_cell_label
from hunt.rules import RuleOptions
from hunt.search import SearchResult
from hunt.world import Cell, Tile, World

LINE_WIDTH = 100
CELL_WIDTH = 7


def format_number(value: float) -> str:
    return f"{value:.6f}".rstrip("0").rstrip(".")


def format_heading(title: str) -> str:
    return f"\n{title.upper()}\n{'-' * LINE_WIDTH}"


def format_table(headers: Sequence[str], rows: Sequence[Sequence[object]]) -> str:
    text_rows = [[str(value) for value in row] for row in rows]
    widths = [
        max(len(header), *(len(row[index]) for row in text_rows))
        for index, header in enumerate(headers)
    ]

    def format_row(values: Sequence[str]) -> str:
        return "  ".join(value.ljust(width) for value, width in zip(values, widths)).rstrip()

    divider = "  ".join("-" * width for width in widths)
    return "\n".join([format_row(headers), divider, *(format_row(row) for row in text_rows)])


def format_rules(options: RuleOptions) -> str:
    push_cost = "is charged for every cell" if options.charge_for_push else "costs nothing extra"
    return "\n".join(
        [
            f"  Goal        Collect every treasure using the least {options.objective}.",
            "  Cost        Energy for a move = steps per cell x energy per step.",
            "  Timing      A trap or reward changes the cost of the moves after it.",
            "  Duration    Effects last for the rest of the hunt and stack.",
            "  Triggering  Each trap or reward cell works once. Trap 3 always pushes.",
            f"  Trap 3      The push {push_cost} and stops early at an obstacle or edge.",
            "  Trap 4      Collected treasures are safe. Losing any treasure is a dead end.",
        ]
    )


def format_map(world: World, cell_text: Mapping[Cell, str] | None = None) -> str:
    """Draw the map with even columns half a line lower, as in the brief."""
    replacements = cell_text or {}
    lines = []
    for half_row in range(2 * world.row_count + 1):
        line = ""
        for column in range(world.column_count):
            row, is_between_rows = divmod(half_row - (1 if column % 2 == 0 else 0), 2)
            cell = (column, row)
            if is_between_rows or cell not in world.tiles:
                line += " " * CELL_WIDTH
                continue
            label = "####" if world.tiles[cell] is Tile.OBSTACLE else get_cell_label(world, cell)
            line += (replacements.get(cell) or label or ".").center(CELL_WIDTH)
        if line.strip():
            lines.append("  " + line.rstrip())
    return "\n".join(lines)


def format_route_map(world: World, result: SearchResult) -> str:
    move_numbers: dict[Cell, list[str]] = {}
    for number, move in enumerate(result.moves, start=1):
        move_numbers.setdefault(move.to_cell, []).append(str(number))
    return format_map(world, {cell: ",".join(numbers) for cell, numbers in move_numbers.items()})


def format_move_table(world: World, result: SearchResult) -> str:
    rows = []
    running_energy = 0.0
    for number, move in enumerate(result.moves, start=1):
        running_energy += move.energy
        rows.append(
            [
                number,
                move.from_cell,
                move.to_cell,
                format_number(move.energy_per_step),
                format_number(move.steps_per_cell),
                format_number(move.energy),
                format_number(running_energy),
                f"{len(move.next_state.collected)}/{len(world.treasure_cells)}",
                "; ".join(move.events),
            ]
        )
    headers = [
        "Move", "From", "To", "Energy/step", "Steps/cell", "Energy", "Total", "Gems", "Event",
    ]
    return format_table(headers, rows)


def format_summary(result: SearchResult, check_report: CheckReport) -> str:
    treasure_order = " -> ".join(str(cell) for cell in result.treasure_order)
    check_text = "passed" if check_report.is_valid else "FAILED: " + " ".join(check_report.problems)
    return "\n".join(
        [
            f"  Algorithm          {result.algorithm.value}",
            f"  Total energy       {format_number(result.total_energy)}",
            f"  Total steps        {format_number(result.total_steps)}",
            f"  Moves              {len(result.moves)}",
            f"  Treasure order     {treasure_order}",
            f"  States explored    {result.explored_count}",
            f"  Search time        {result.runtime_ms:.1f} ms",
            f"  Independent check  {check_text}",
        ]
    )


def format_comparison(routes: Mapping[str, SearchResult]) -> str:
    rows = [
        [
            name,
            format_number(result.total_energy) if result.is_solved else "no route",
            format_number(result.total_steps) if result.is_solved else "-",
            len(result.moves) if result.is_solved else "-",
            result.explored_count,
        ]
        for name, result in routes.items()
    ]
    return format_table(["Route", "Energy", "Steps", "Moves", "States explored"], rows)


def format_solution(world: World, result: SearchResult, check_report: CheckReport) -> str:
    return "\n".join(
        [
            format_heading("Route, move by move"),
            "Cells are written as (column, row), counted from the entry cell at (0, 0).\n",
            format_move_table(world, result),
            format_heading("Route on the map"),
            "Each number is the move that landed on that cell.\n",
            format_route_map(world, result),
            format_heading("Result"),
            format_summary(result, check_report),
        ]
    )
