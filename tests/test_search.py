import itertools
import random
import unittest

from hunt.checker import check_result, replay_route
from hunt.rules import RuleOptions, State
from hunt.search import (
    Algorithm,
    count_possible_states,
    find_comparison_routes,
    find_route,
    make_admissible_heuristic,
    make_plain_distance_heuristic,
)
from hunt.world import DIRECTIONS, Tile, create_random_world, load_world
from tests.helpers import make_world

RANDOM_MAP_COUNT = 25


class AssignmentMapTests(unittest.TestCase):
    def test_expected_costs(self):
        world = load_world()
        cases = (
            (RuleOptions(), "total_energy", 6),
            (RuleOptions(objective="steps"), "total_steps", 10),
            (RuleOptions(avoid_traps=True), "total_energy", 7.6875),
            (RuleOptions(charge_for_push=True), "total_energy", 7.4375),
        )
        for options, total_name, expected_cost in cases:
            for algorithm in (Algorithm.A_STAR, Algorithm.UNIFORM_COST):
                with self.subTest(options=options, algorithm=algorithm):
                    result = find_route(world, algorithm, options)
                    self.assertEqual(getattr(result, total_name), expected_cost)
                    self.assertEqual(check_result(world, result).problems, ())

    def test_every_comparison_route_passes_the_checker(self):
        world = load_world()
        for name, result in find_comparison_routes(world).items():
            with self.subTest(route=name):
                self.assertTrue(result.is_solved)
                self.assertEqual(check_result(world, result).problems, ())

    def test_heuristic_never_overestimates_along_the_best_route(self):
        world = load_world()
        result = find_route(world)
        admissible_estimate = make_admissible_heuristic(world)
        remaining_cost = result.total_energy
        state = State(world.start_cell)
        for move in result.moves:
            self.assertLessEqual(admissible_estimate(state), remaining_cost)
            remaining_cost -= move.energy
            state = move.next_state

    def test_plain_distance_heuristic_misses_the_best_route(self):
        world = load_world()
        result = find_route(world, heuristic=make_plain_distance_heuristic(world))
        self.assertEqual(result.total_energy, 6.375)


class OptimalityTests(unittest.TestCase):
    def test_a_star_matches_uniform_cost_on_random_maps(self):
        random_source = random.Random(3206)
        for map_number in range(RANDOM_MAP_COUNT):
            world = create_random_world(random_source)
            with self.subTest(map_number=map_number):
                a_star = find_route(world, Algorithm.A_STAR)
                uniform_cost = find_route(world, Algorithm.UNIFORM_COST)
                self.assertEqual(a_star.is_solved, uniform_cost.is_solved)
                self.assertEqual(a_star.total_energy, uniform_cost.total_energy)
                if a_star.is_solved:
                    self.assertEqual(check_result(world, a_star).problems, ())

    def test_explored_states_stay_within_the_theoretical_limit(self):
        self.assertEqual(count_possible_states(load_world()), 51 * 2 ** (4 + 7))
        small_world = make_world(
            2, 2, {(0, 1): Tile.REWARD_1, (1, 0): Tile.TRAP_2, (1, 1): Tile.TREASURE}
        )
        for world in (load_world(), small_world):
            for algorithm in Algorithm:
                explored_count = find_route(world, algorithm).explored_count
                self.assertLessEqual(explored_count, count_possible_states(world))

    def test_a_star_matches_an_exhaustive_search_on_a_tiny_map(self):
        world = make_world(
            3, 3, {
                (1, 0): Tile.TRAP_1, (0, 1): Tile.REWARD_1, (1, 1): Tile.TREASURE,
                (2, 1): Tile.TRAP_3, (2, 2): Tile.TREASURE,
            },
        )
        result = find_route(world)
        self.assertLessEqual(len(result.moves), 5)
        best_energy = min(
            report.energy
            for length in range(1, 6)
            for directions in itertools.product(DIRECTIONS, repeat=length)
            if (report := replay_route(world, directions)).is_valid
        )
        self.assertEqual(result.total_energy, best_energy)


class UnsolvableMapTests(unittest.TestCase):
    def test_walled_off_treasure(self):
        world = make_world(1, 3, {(0, 1): Tile.OBSTACLE, (0, 2): Tile.TREASURE})
        for algorithm in Algorithm:
            self.assertFalse(find_route(world, algorithm).is_solved)

    def test_trap_4_in_the_only_corridor(self):
        world = make_world(1, 3, {(0, 1): Tile.TRAP_4, (0, 2): Tile.TREASURE})
        for algorithm in Algorithm:
            self.assertFalse(find_route(world, algorithm).is_solved)

    def test_map_without_treasures_needs_no_moves(self):
        result = find_route(make_world(1, 2, {}))
        self.assertTrue(result.is_solved)
        self.assertEqual(result.moves, ())


class CheckerTests(unittest.TestCase):
    def test_blocked_and_incomplete_routes_are_reported(self):
        world = load_world()
        self.assertIn("blocked cell", replay_route(world, ["N"]).problems[0])
        self.assertIn("Collected 0 of 4", replay_route(world, ["S"]).problems[-1])

    def test_traps_are_reported_when_they_should_be_avoided(self):
        report = replay_route(load_world(), ["SE"], avoid_traps=True)
        self.assertIn("enters a trap", report.problems[0])


if __name__ == "__main__":
    unittest.main()
