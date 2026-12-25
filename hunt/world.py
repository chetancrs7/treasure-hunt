"""Map data and hexagon geometry for the virtual world.

Cells are (column, row) pairs counted from zero. The grid uses the "even-q"
layout, where even columns sit half a cell lower than odd columns.
"""

from __future__ import annotations

import random
from collections.abc import Iterable
from dataclasses import dataclass
from enum import Enum
from functools import cached_property
from pathlib import Path

Cell = tuple[int, int]

DEFAULT_MAP_PATH = Path(__file__).with_name("locations.txt")
COLUMN_COUNT = 10
ROW_COUNT = 6

# Both tables list the directions in the same order, so a direction keeps its
# meaning when a move crosses between odd and even columns.
DIRECTIONS = ("NE", "SE", "S", "SW", "NW", "N")
EVEN_COLUMN_OFFSETS = ((1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (0, -1))
ODD_COLUMN_OFFSETS = ((1, -1), (1, 0), (0, 1), (-1, 0), (-1, -1), (0, -1))


class MapError(ValueError):
    """Raised when a map file cannot be used."""


class Tile(Enum):
    EMPTY = "."
    OBSTACLE = "OB"
    TREASURE = "TR"
    TRAP_1 = "TP1"
    TRAP_2 = "TP2"
    TRAP_3 = "TP3"
    TRAP_4 = "TP4"
    REWARD_1 = "RW1"
    REWARD_2 = "RW2"

    @property
    def is_trap(self) -> bool:
        return self.value.startswith("TP")

    @property
    def is_reward(self) -> bool:
        return self.value.startswith("RW")


@dataclass(frozen=True, eq=False)
class World:
    tiles: dict[Cell, Tile]
    start_cell: Cell = (0, 0)

    def __post_init__(self) -> None:
        if self.tiles.get(self.start_cell) is not Tile.EMPTY:
            raise MapError(f"The entry cell {self.start_cell} must be an empty cell.")

    @cached_property
    def column_count(self) -> int:
        return max(column for column, _ in self.tiles) + 1

    @cached_property
    def row_count(self) -> int:
        return max(row for _, row in self.tiles) + 1

    @cached_property
    def treasure_cells(self) -> frozenset[Cell]:
        return self.cells_of(Tile.TREASURE)

    @cached_property
    def open_cells(self) -> tuple[Cell, ...]:
        return tuple(cell for cell in self.tiles if self.is_open(cell))

    def cells_of(self, *wanted_tiles: Tile) -> frozenset[Cell]:
        return frozenset(cell for cell, tile in self.tiles.items() if tile in wanted_tiles)

    def is_open(self, cell: Cell) -> bool:
        """Return True when the cell is on the map and is not an obstacle."""
        return cell in self.tiles and self.tiles[cell] is not Tile.OBSTACLE


def get_hex_neighbours(cell: Cell) -> dict[str, Cell]:
    """Return the six adjacent positions keyed by direction.

    Positions can fall outside the map, so check them with World.is_open.
    Time and space: O(1), as there are always six directions.
    """
    column, row = cell
    offsets = EVEN_COLUMN_OFFSETS if column % 2 == 0 else ODD_COLUMN_OFFSETS
    return {
        direction: (column + column_offset, row + row_offset)
        for direction, (column_offset, row_offset) in zip(DIRECTIONS, offsets)
    }


def get_hex_distance(first_cell: Cell, second_cell: Cell) -> int:
    """Return the number of moves between two cells on an empty grid.

    Time and space: O(1).
    """
    first_column, first_row = first_cell
    second_column, second_row = second_cell
    column_change = first_column - second_column
    # Convert the offset rows to axial rows so that distances can be compared.
    row_change = (first_row - (first_column + first_column % 2) // 2) - (
        second_row - (second_column + second_column % 2) // 2
    )
    return max(abs(column_change), abs(row_change), abs(column_change + row_change))


def build_world(tile_codes: Iterable[str], column_count: int, row_count: int) -> World:
    """Build a world from tile codes listed column by column, top to bottom.

    Time and space: O(N) for N map cells.
    """
    codes = list(tile_codes)
    expected_count = column_count * row_count
    if len(codes) != expected_count:
        raise MapError(f"Expected {expected_count} map cells but found {len(codes)}.")

    tiles = {}
    for index, code in enumerate(codes):
        try:
            tiles[divmod(index, row_count)] = Tile(code)
        except ValueError:
            raise MapError(f"Unknown tile code {code!r} on line {index + 1}.") from None
    return World(tiles)


def load_world(map_path: Path | str = DEFAULT_MAP_PATH) -> World:
    """Load a map file that holds one tile code per line."""
    try:
        text = Path(map_path).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as error:
        raise MapError(f"Cannot read the map file {map_path}: {error}") from error
    codes = [line.strip() or Tile.EMPTY.value for line in text.splitlines()]
    return build_world(codes, COLUMN_COUNT, ROW_COUNT)


def create_random_world(random_source: random.Random) -> World:
    """Shuffle the assignment's tiles into new positions, keeping the entry cell empty."""
    tiles = load_world().tiles
    cells = [cell for cell in tiles if cell != (0, 0)]
    shuffled_tiles = [tiles[cell] for cell in cells]
    random_source.shuffle(shuffled_tiles)
    return World({(0, 0): Tile.EMPTY, **dict(zip(cells, shuffled_tiles))})
