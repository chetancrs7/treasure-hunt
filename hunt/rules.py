"""State representation, transition model, cost function and goal test.

The symbols in the complexity notes are defined in search.py.
"""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass

from hunt.world import DIRECTIONS, Cell, Tile, World, get_hex_neighbours

PUSH_DISTANCE = 2
OBJECTIVES = ("energy", "steps")
SINGLE_USE_TILES = frozenset(
    {Tile.TRAP_1, Tile.TRAP_2, Tile.TRAP_4, Tile.REWARD_1, Tile.REWARD_2}
)
EVENT_DESCRIPTIONS = {
    Tile.TRAP_1: "Trap 1: energy per step doubled",
    Tile.TRAP_2: "Trap 2: steps per cell doubled",
    Tile.TRAP_4: "Trap 4: uncollected treasures removed",
    Tile.REWARD_1: "Reward 1: energy per step halved",
    Tile.REWARD_2: "Reward 2: steps per cell halved",
}


@dataclass(frozen=True)
class RuleOptions:
    """Choices for the parts of the brief that are open to interpretation."""

    objective: str = "energy"
    avoid_traps: bool = False
    charge_for_push: bool = False

    def __post_init__(self) -> None:
        if self.objective not in OBJECTIVES:
            raise ValueError(f"The objective must be one of {OBJECTIVES}.")


DEFAULT_OPTIONS = RuleOptions()


@dataclass(frozen=True)
class State:
    """Everything that can affect the cost or outcome of future moves.

    The energy and step multipliers are not stored because they follow from
    the traps and rewards that have been triggered.
    """

    cell: Cell
    collected: frozenset[Cell] = frozenset()
    triggered: frozenset[Cell] = frozenset()
    treasures_lost: bool = False


@dataclass(frozen=True)
class Move:
    direction: str
    from_cell: Cell
    path: tuple[Cell, ...]
    energy_per_step: float
    steps_per_cell: float
    steps: float
    energy: float
    events: tuple[str, ...]
    next_state: State

    @property
    def to_cell(self) -> Cell:
        return self.path[-1]


def get_energy_per_step(world: World, state: State) -> float:
    return _get_multiplier(world, state, Tile.TRAP_1, Tile.REWARD_1)


def get_steps_per_cell(world: World, state: State) -> float:
    return _get_multiplier(world, state, Tile.TRAP_2, Tile.REWARD_2)


def _get_multiplier(
    world: World, state: State, doubling_tile: Tile, halving_tile: Tile
) -> float:
    multiplier = 1.0
    for cell in state.triggered:
        if world.tiles[cell] is doubling_tile:
            multiplier *= 2
        elif world.tiles[cell] is halving_tile:
            multiplier /= 2
    return multiplier


def trace_path(
    world: World, from_cell: Cell, direction: str, options: RuleOptions
) -> tuple[Cell, ...]:
    """Return every cell crossed by a move, or an empty tuple if it is not allowed.

    Trap 3 pushes the player on in the same direction. A push stops early at an
    obstacle or the edge of the map.

    Time and space: O(L).
    """
    entered_cell = get_hex_neighbours(from_cell)[direction]
    if not world.is_open(entered_cell):
        return ()
    if options.avoid_traps and world.tiles[entered_cell].is_trap:
        return ()

    path = [entered_cell]
    while world.tiles[path[-1]] is Tile.TRAP_3:
        length_before_push = len(path)
        for _ in range(PUSH_DISTANCE):
            pushed_cell = get_hex_neighbours(path[-1])[direction]
            if not world.is_open(pushed_cell):
                break
            path.append(pushed_cell)
        if len(path) == length_before_push:
            break
    return tuple(path)


def apply_move(
    world: World, state: State, direction: str, options: RuleOptions = DEFAULT_OPTIONS
) -> Move | None:
    """Return the outcome of a move, or None if the way is blocked.

    A move is charged at the rates in force before it starts. Only the cell
    where the player lands takes effect, not a cell crossed during a push.

    Time and space: O(T + E + L), as the sets in the state are read and copied.
    """
    path = trace_path(world, state.cell, direction, options)
    if not path:
        return None

    energy_per_step = get_energy_per_step(world, state)
    steps_per_cell = get_steps_per_cell(world, state)
    charged_cell_count = len(path) if options.charge_for_push else 1
    steps = steps_per_cell * charged_cell_count

    landing_cell = path[-1]
    landing_tile = world.tiles[landing_cell]
    collected = state.collected
    triggered = state.triggered
    treasures_lost = state.treasures_lost
    events = []

    if world.tiles[path[0]] is Tile.TRAP_3:
        pushed_count = len(path) - 1
        unit = "cell" if pushed_count == 1 else "cells"
        events.append(
            f"Trap 3: pushed {pushed_count} {unit}" if pushed_count else "Trap 3: push blocked"
        )

    if landing_tile is Tile.TREASURE and landing_cell not in collected and not treasures_lost:
        collected = collected | {landing_cell}
        events.append("Treasure collected")
    elif landing_tile in SINGLE_USE_TILES and landing_cell not in triggered:
        triggered = triggered | {landing_cell}
        events.append(EVENT_DESCRIPTIONS[landing_tile])
        if landing_tile is Tile.TRAP_4 and collected != world.treasure_cells:
            treasures_lost = True

    return Move(
        direction=direction,
        from_cell=state.cell,
        path=path,
        energy_per_step=energy_per_step,
        steps_per_cell=steps_per_cell,
        steps=steps,
        energy=steps * energy_per_step,
        events=tuple(events),
        next_state=State(landing_cell, collected, triggered, treasures_lost),
    )


def get_legal_moves(world: World, state: State, options: RuleOptions) -> Iterator[Move]:
    for direction in DIRECTIONS:
        move = apply_move(world, state, direction, options)
        if move is not None:
            yield move


def get_move_cost(move: Move, options: RuleOptions) -> float:
    return move.energy if options.objective == "energy" else move.steps


def is_goal(world: World, state: State) -> bool:
    """Check what was collected, so that losing treasures to Trap 4 is never a win."""
    return state.collected == world.treasure_cells
