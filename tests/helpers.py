"""Shared helpers for building small test maps."""

from __future__ import annotations

from hunt.world import Cell, Tile, World


def make_world(column_count: int, row_count: int, special_tiles: dict[Cell, Tile]) -> World:
    tiles = {
        (column, row): Tile.EMPTY for column in range(column_count) for row in range(row_count)
    }
    tiles.update(special_tiles)
    return World(tiles)
