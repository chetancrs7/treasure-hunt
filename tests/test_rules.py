import unittest

from hunt.rules import RuleOptions, State, apply_move, is_goal
from hunt.world import Tile
from tests.helpers import make_world


def follow(world, directions, options=RuleOptions()):
    """Apply several moves and return them as a list."""
    state = State(world.start_cell)
    moves = []
    for direction in directions:
        move = apply_move(world, state, direction, options)
        moves.append(move)
        state = move.next_state
    return moves


class CostTests(unittest.TestCase):
    def check_second_move(self, tile, expected_steps, expected_energy):
        world = make_world(1, 3, {(0, 1): tile})
        first_move, second_move = follow(world, ["S", "S"])
        self.assertEqual((first_move.steps, first_move.energy), (1, 1))
        self.assertEqual((second_move.steps, second_move.energy), (expected_steps, expected_energy))

    def test_plain_move_costs_one_step_and_one_energy(self):
        self.check_second_move(Tile.EMPTY, 1, 1)

    def test_trap_1_doubles_energy_only(self):
        self.check_second_move(Tile.TRAP_1, 1, 2)

    def test_trap_2_doubles_steps_and_therefore_energy(self):
        self.check_second_move(Tile.TRAP_2, 2, 2)

    def test_reward_1_halves_energy_only(self):
        self.check_second_move(Tile.REWARD_1, 1, 0.5)

    def test_reward_2_halves_steps_and_therefore_energy(self):
        self.check_second_move(Tile.REWARD_2, 0.5, 0.5)

    def test_effects_of_the_same_kind_stack(self):
        world = make_world(1, 4, {(0, 1): Tile.REWARD_1, (0, 2): Tile.REWARD_1})
        self.assertEqual([move.energy for move in follow(world, "SSS")], [1, 0.5, 0.25])

    def test_steps_and_energy_multiply(self):
        world = make_world(1, 4, {(0, 1): Tile.TRAP_1, (0, 2): Tile.TRAP_2})
        self.assertEqual(follow(world, "SSS")[-1].energy, 4)

    def test_each_cell_works_once(self):
        world = make_world(1, 3, {(0, 1): Tile.REWARD_1})
        self.assertEqual([move.energy for move in follow(world, "SNSN")], [1, 0.5, 0.5, 0.5])


class TrapThreeTests(unittest.TestCase):
    def test_push_continues_two_cells_in_the_same_direction(self):
        world = make_world(5, 5, {(1, 3): Tile.TRAP_3})
        move = follow(world, ["S", "S", "S", "NE"])[-1]
        self.assertEqual(move.path, ((1, 3), (2, 2), (3, 2)))
        self.assertEqual(move.energy, 1)

    def test_push_is_charged_when_that_option_is_on(self):
        world = make_world(1, 4, {(0, 1): Tile.TRAP_3})
        move = follow(world, ["S"], RuleOptions(charge_for_push=True))[0]
        self.assertEqual((move.steps, move.energy), (3, 3))

    def test_push_stops_at_an_obstacle(self):
        world = make_world(1, 4, {(0, 1): Tile.TRAP_3, (0, 3): Tile.OBSTACLE})
        self.assertEqual(follow(world, ["S"])[0].to_cell, (0, 2))

    def test_push_stops_at_the_edge(self):
        world = make_world(1, 2, {(0, 1): Tile.TRAP_3})
        move = follow(world, ["S"])[0]
        self.assertEqual(move.to_cell, (0, 1))
        self.assertEqual(move.events, ("Trap 3: push blocked",))

    def test_landing_on_a_second_trap_3_pushes_again(self):
        world = make_world(1, 6, {(0, 1): Tile.TRAP_3, (0, 3): Tile.TRAP_3})
        self.assertEqual(follow(world, ["S"])[0].to_cell, (0, 5))

    def test_only_the_landing_cell_takes_effect(self):
        world = make_world(
            1, 4, {(0, 1): Tile.TRAP_3, (0, 2): Tile.REWARD_1, (0, 3): Tile.TREASURE}
        )
        state = follow(world, ["S"])[0].next_state
        self.assertEqual(state.collected, {(0, 3)})
        self.assertEqual(state.triggered, frozenset())


class TrapFourTests(unittest.TestCase):
    def test_collected_treasures_are_safe_and_the_rest_are_lost(self):
        world = make_world(
            1, 4, {(0, 1): Tile.TREASURE, (0, 2): Tile.TRAP_4, (0, 3): Tile.TREASURE}
        )
        state = follow(world, "SSS")[-1].next_state
        self.assertEqual(state.collected, {(0, 1)})
        self.assertTrue(state.treasures_lost)
        self.assertFalse(is_goal(world, state))

    def test_nothing_is_lost_once_every_treasure_is_collected(self):
        world = make_world(1, 3, {(0, 1): Tile.TREASURE, (0, 2): Tile.TRAP_4})
        state = follow(world, "SS")[-1].next_state
        self.assertFalse(state.treasures_lost)
        self.assertTrue(is_goal(world, state))


class MovementTests(unittest.TestCase):
    def test_obstacles_and_edges_block_a_move(self):
        world = make_world(1, 2, {(0, 1): Tile.OBSTACLE})
        self.assertIsNone(apply_move(world, State((0, 0)), "S"))
        self.assertIsNone(apply_move(world, State((0, 0)), "N"))

    def test_traps_are_blocked_when_they_are_avoided(self):
        world = make_world(1, 2, {(0, 1): Tile.TRAP_1})
        self.assertIsNone(apply_move(world, State((0, 0)), "S", RuleOptions(avoid_traps=True)))

    def test_unknown_objective_is_rejected(self):
        with self.assertRaises(ValueError):
            RuleOptions(objective="time")


if __name__ == "__main__":
    unittest.main()
