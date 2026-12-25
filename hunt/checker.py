"""Independent route checker.

This module repeats the rules of the brief in a different way and must not
import the movement or cost code from rules.py. Sharing that code would let the
same mistake pass unnoticed in both places.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from hunt.search import SearchResult
from hunt.world import Cell, World

# Directions in axial coordinates, where each one is the same for every column.
AXIAL_STEPS = {
    "N": (0, -1),
    "NE": (1, -1),
    "SE": (1, 0),
    "S": (0, 1),
    "SW": (-1, 1),
    "NW": (-1, 0),
}


@dataclass(frozen=True)
class CheckReport:
    energy: float
    steps: float
    visited_cells: tuple[Cell, ...]
    treasure_count: int
    problems: tuple[str, ...]

    @property
    def is_valid(self) -> bool:
        return not self.problems


def _shift(cell: Cell, direction: str) -> Cell:
    column, row = cell
    axial_row = row - (column + 1) // 2
    column_step, row_step = AXIAL_STEPS[direction]
    new_column = column + column_step
    return new_column, axial_row + row_step + (new_column + 1) // 2


def replay_route(
    world: World,
    directions: Sequence[str],
    avoid_traps: bool = False,
    charge_for_push: bool = False,
) -> CheckReport:
    """Walk a list of directions and recalculate its cost from the start.

    Time: O(N + K x L) for N map cells and K moves of up to L cells each.
    Space: O(N + K).
    """
    codes = {cell: tile.value for cell, tile in world.tiles.items()}
    remaining_treasures = {cell for cell, code in codes.items() if code == "TR"}
    cell = world.start_cell
    energy_rate = step_rate = 1.0
    energy = steps = 0.0
    treasure_count = 0
    visited_cells = [cell]
    problems = []

    def is_blocked(position: Cell) -> bool:
        return codes.get(position, "OB") == "OB"

    for move_number, direction in enumerate(directions, start=1):
        target = _shift(cell, direction)
        if is_blocked(target):
            problems.append(f"Move {move_number} enters a blocked cell {target}.")
            break
        if avoid_traps and codes[target].startswith("TP"):
            problems.append(f"Move {move_number} enters a trap at {target}.")

        charged_cells = 1
        while codes[target] == "TP3":
            first_cell = _shift(target, direction)
            if is_blocked(first_cell):
                break
            second_cell = _shift(first_cell, direction)
            is_short_push = is_blocked(second_cell)
            target = first_cell if is_short_push else second_cell
            if charge_for_push:
                charged_cells += 1 if is_short_push else 2

        steps += step_rate * charged_cells
        energy += step_rate * charged_cells * energy_rate
        cell = target
        visited_cells.append(cell)

        code = codes[cell]
        if code == "TR" and cell in remaining_treasures:
            remaining_treasures.remove(cell)
            treasure_count += 1
        elif code == "TP1":
            energy_rate *= 2
        elif code == "TP2":
            step_rate *= 2
        elif code == "RW1":
            energy_rate /= 2
        elif code == "RW2":
            step_rate /= 2
        elif code == "TP4":
            remaining_treasures.clear()
        if code in ("TP1", "TP2", "TP4", "RW1", "RW2"):
            codes[cell] = "."

    if treasure_count != len(world.treasure_cells):
        problems.append(
            f"Collected {treasure_count} of {len(world.treasure_cells)} treasures."
        )
    return CheckReport(energy, steps, tuple(visited_cells), treasure_count, tuple(problems))


def check_result(world: World, result: SearchResult) -> CheckReport:
    """Replay a search result and compare its totals with the recalculated ones."""
    report = replay_route(
        world,
        [move.direction for move in result.moves],
        result.options.avoid_traps,
        result.options.charge_for_push,
    )
    problems = list(report.problems)
    if report.energy != result.total_energy:
        problems.append(f"Energy is {report.energy:g}, not {result.total_energy:g}.")
    if report.steps != result.total_steps:
        problems.append(f"Steps are {report.steps:g}, not {result.total_steps:g}.")
    claimed_cells = (world.start_cell, *(move.to_cell for move in result.moves))
    if report.visited_cells != claimed_cells:
        problems.append("The route visits different cells when it is replayed.")
    return CheckReport(
        report.energy,
        report.steps,
        report.visited_cells,
        report.treasure_count,
        tuple(problems),
    )
