import random
import tempfile
import unittest
from pathlib import Path

from hunt.rules import RuleOptions
from hunt.search import count_moves_to_cell
from hunt.world import (
    COLUMN_COUNT,
    DEFAULT_MAP_PATH,
    ROW_COUNT,
    MapError,
    Tile,
    build_world,
    create_random_world,
    get_hex_distance,
    get_hex_neighbours,
    load_world,
)
from tests.helpers import make_world


class HexGeometryTests(unittest.TestCase):
    def test_neighbours_of_an_even_column(self):
        self.assertEqual(
            get_hex_neighbours((8, 1)),
            {"NE": (9, 1), "SE": (9, 2), "S": (8, 2), "SW": (7, 2), "NW": (7, 1), "N": (8, 0)},
        )

    def test_neighbours_of_an_odd_column(self):
        self.assertEqual(
            get_hex_neighbours((3, 1)),
            {"NE": (4, 0), "SE": (4, 1), "S": (3, 2), "SW": (2, 1), "NW": (2, 0), "N": (3, 0)},
        )

    def test_opposite_directions_cancel_out(self):
        opposites = {"N": "S", "S": "N", "NE": "SW", "SW": "NE", "SE": "NW", "NW": "SE"}
        for cell in load_world().tiles:
            for direction, neighbour in get_hex_neighbours(cell).items():
                self.assertEqual(get_hex_neighbours(neighbour)[opposites[direction]], cell)

    def test_distance_matches_counted_moves_on_an_empty_map(self):
        world = make_world(COLUMN_COUNT, ROW_COUNT, {})
        for target_cell in ((0, 0), (5, 3), (9, 5)):
            move_counts = count_moves_to_cell(world, target_cell, RuleOptions())
            for cell, move_count in move_counts.items():
                self.assertEqual(get_hex_distance(cell, target_cell), move_count)


class MapTests(unittest.TestCase):
    def test_assignment_map_matches_the_brief(self):
        world = load_world()
        expected_cells = {
            Tile.OBSTACLE: {
                (0, 3), (2, 2), (3, 3), (4, 2), (4, 4), (6, 3), (6, 4), (7, 4), (8, 1),
            },
            Tile.TREASURE: {(3, 4), (4, 1), (7, 3), (9, 3)},
            Tile.TRAP_1: {(8, 2)},
            Tile.TRAP_2: {(1, 1), (2, 4)},
            Tile.TRAP_3: {(5, 3), (6, 1)},
            Tile.TRAP_4: {(3, 1)},
            Tile.REWARD_1: {(1, 3), (4, 0)},
            Tile.REWARD_2: {(5, 5), (7, 2)},
        }
        for tile, cells in expected_cells.items():
            with self.subTest(tile=tile):
                self.assertEqual(world.cells_of(tile), cells)

    def test_positions_outside_the_map_are_not_open(self):
        world = load_world()
        for cell in ((-1, 0), (0, -1), (COLUMN_COUNT, 0), (0, ROW_COUNT)):
            self.assertFalse(world.is_open(cell))
        self.assertFalse(world.is_open((0, 3)))
        self.assertTrue(world.is_open((0, 0)))

    def test_bad_maps_give_a_clear_error(self):
        with self.assertRaisesRegex(MapError, "Expected 4 map cells"):
            build_world([".", "."], 2, 2)
        with self.assertRaisesRegex(MapError, "Unknown tile code 'ZZ' on line 2"):
            build_world([".", "ZZ", ".", "."], 2, 2)
        with self.assertRaisesRegex(MapError, "entry cell"):
            build_world(["OB", ".", ".", "."], 2, 2)
        with self.assertRaisesRegex(MapError, "Cannot read"):
            load_world("missing_map.txt")

    def test_blank_lines_are_empty_cells(self):
        text = DEFAULT_MAP_PATH.read_text(encoding="utf-8")
        with tempfile.TemporaryDirectory() as folder:
            map_path = Path(folder) / "map.txt"
            map_path.write_text(text.replace(".", "") + "\n", encoding="utf-8")
            self.assertEqual(load_world(map_path).tiles, load_world().tiles)

    def test_random_maps_keep_the_same_tiles(self):
        random_world = create_random_world(random.Random(1))
        self.assertIs(random_world.tiles[(0, 0)], Tile.EMPTY)
        for tile in Tile:
            self.assertEqual(
                len(random_world.cells_of(tile)), len(load_world().cells_of(tile))
            )


if __name__ == "__main__":
    unittest.main()
