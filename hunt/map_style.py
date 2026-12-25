"""Labels, colours and drawing geometry shared by every display."""

from __future__ import annotations

import math

from hunt.world import Cell, Tile, World

TILE_LABELS = {
    Tile.EMPTY: "",
    Tile.OBSTACLE: "",
    Tile.TREASURE: "Gem",
    Tile.TRAP_1: "T1",
    Tile.TRAP_2: "T2",
    Tile.TRAP_3: "T3",
    Tile.TRAP_4: "T4",
    Tile.REWARD_1: "R1",
    Tile.REWARD_2: "R2",
}

EMPTY_COLOUR = "#ffffff"
OBSTACLE_COLOUR = "#7f7f7f"
TREASURE_COLOUR = "#ffb84d"
TRAP_COLOUR = "#d9b3e0"
REWARD_COLOUR = "#8fd3cc"
BORDER_COLOUR = "#a9b0ba"
TEXT_COLOUR = "#1f2328"
MUTED_TEXT_COLOUR = "#5b6470"
ROUTE_COLOUR = "#1d4ed8"

LEGEND_ENTRIES = (
    (TREASURE_COLOUR, "Treasure (Gem)"),
    (TRAP_COLOUR, "Trap (T1 to T4)"),
    (REWARD_COLOUR, "Reward (R1, R2)"),
    (OBSTACLE_COLOUR, "Obstacle"),
)


def get_tile_colour(tile: Tile) -> str:
    if tile.is_trap:
        return TRAP_COLOUR
    if tile.is_reward:
        return REWARD_COLOUR
    if tile is Tile.TREASURE:
        return TREASURE_COLOUR
    if tile is Tile.OBSTACLE:
        return OBSTACLE_COLOUR
    return EMPTY_COLOUR


def get_cell_label(world: World, cell: Cell) -> str:
    return "Start" if cell == world.start_cell else TILE_LABELS[world.tiles[cell]]


def get_cell_centre(cell: Cell, radius: float) -> tuple[float, float]:
    """Return the centre of a cell, with y increasing down the map."""
    column, row = cell
    lowered_by = 0.5 if column % 2 == 0 else 0.0
    return 1.5 * radius * column, math.sqrt(3) * radius * (row + lowered_by)


def get_hex_corners(centre: tuple[float, float], radius: float) -> list[tuple[float, float]]:
    centre_x, centre_y = centre
    return [
        (
            centre_x + radius * math.cos(math.radians(60 * corner)),
            centre_y + radius * math.sin(math.radians(60 * corner)),
        )
        for corner in range(6)
    ]
