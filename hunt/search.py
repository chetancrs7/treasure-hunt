"""Search algorithms and heuristics for collecting every treasure.

The complexity notes in this project use these symbols:

    C  open cells on the map
    T  treasures
    E  traps and rewards that change a multiplier (Traps 1 and 2, Rewards 1 and 2)
    S  possible states, at most C x 2^(T + E)
    L  cells crossed in one move, which is 1 unless Trap 3 pushes the player

S grows this way because each treasure is either collected or not, and each
trap or reward is either used or not. Trap 4 adds no states, because using it
too early ends the route.
"""

from __future__ import annotations

import heapq
import itertools
import logging
import math
import time
from collections import deque
from collections.abc import Callable
from dataclasses import dataclass
from enum import Enum

from hunt.rules import (
    DEFAULT_OPTIONS,
    Move,
    RuleOptions,
    State,
    get_energy_per_step,
    get_legal_moves,
    get_move_cost,
    get_steps_per_cell,
    is_goal,
    trace_path,
)
from hunt.world import DIRECTIONS, Cell, Tile, World, get_hex_distance

logger = logging.getLogger(__name__)

Heuristic = Callable[[State], float]


class Algorithm(Enum):
    A_STAR = "A*"
    UNIFORM_COST = "Uniform-cost"
    GREEDY = "Greedy best-first"
    BREADTH_FIRST = "Breadth-first"


@dataclass(frozen=True)
class SearchResult:
    algorithm: Algorithm
    options: RuleOptions
    is_solved: bool
    moves: tuple[Move, ...]
    explored_cells: tuple[Cell, ...]
    peak_queue_size: int
    runtime_ms: float

    @property
    def total_energy(self) -> float:
        return sum(move.energy for move in self.moves)

    @property
    def total_steps(self) -> float:
        return sum(move.steps for move in self.moves)

    @property
    def explored_count(self) -> int:
        return len(self.explored_cells)

    @property
    def treasure_order(self) -> tuple[Cell, ...]:
        order = []
        for move in self.moves:
            if move.to_cell in move.next_state.collected and move.to_cell not in order:
                order.append(move.to_cell)
        return tuple(order)


def count_moves_to_cell(
    world: World, target_cell: Cell, options: RuleOptions
) -> dict[Cell, int]:
    """Return the fewest moves from each cell to the target, including Trap 3 pushes.

    Time: O(C x L) to trace six moves from every cell. Space: O(C).
    """
    origins_by_landing_cell: dict[Cell, set[Cell]] = {cell: set() for cell in world.open_cells}
    for origin in world.open_cells:
        for direction in DIRECTIONS:
            path = trace_path(world, origin, direction, options)
            if path:
                origins_by_landing_cell[path[-1]].add(origin)

    move_counts = {target_cell: 0}
    queue = deque([target_cell])
    while queue:
        landing_cell = queue.popleft()
        for origin in origins_by_landing_cell[landing_cell]:
            if origin not in move_counts:
                move_counts[origin] = move_counts[landing_cell] + 1
                queue.append(origin)
    return move_counts


def make_admissible_heuristic(world: World, options: RuleOptions = DEFAULT_OPTIONS) -> Heuristic:
    """Build a heuristic that never overestimates the remaining cost.

    The player must at least reach the farthest remaining treasure. In the best
    case each of those moves also picks up an unused reward, which halves the
    cost of every move after it. A real route cannot be cheaper than that.

    Setup time: O(T x C x L). Setup space: O(T x C).
    Time for each estimate: O(T + E + C), as at most C moves are added up.
    """
    moves_to_treasure = {
        treasure: count_moves_to_cell(world, treasure, options)
        for treasure in world.treasure_cells
    }
    if options.objective == "energy":
        useful_reward_cells = world.cells_of(Tile.REWARD_1, Tile.REWARD_2)
    else:
        useful_reward_cells = world.cells_of(Tile.REWARD_2)

    def estimate_remaining_cost(state: State) -> float:
        remaining_treasures = world.treasure_cells - state.collected
        if not remaining_treasures:
            return 0.0
        moves_needed = max(
            moves_to_treasure[treasure].get(state.cell, math.inf)
            for treasure in remaining_treasures
        )
        if math.isinf(moves_needed):
            return math.inf

        cost_per_move = get_steps_per_cell(world, state)
        if options.objective == "energy":
            cost_per_move *= get_energy_per_step(world, state)
        unused_reward_count = len(useful_reward_cells - state.triggered)
        return sum(
            cost_per_move / 2 ** min(move_index, unused_reward_count)
            for move_index in range(moves_needed)
        )

    return estimate_remaining_cost


def make_plain_distance_heuristic(world: World) -> Heuristic:
    """Build the simple distance heuristic, kept to show why it is unsuitable.

    It ignores rewards and pushes, so it can overestimate the remaining cost.
    """

    def estimate_by_distance(state: State) -> float:
        remaining_treasures = world.treasure_cells - state.collected
        return max(
            (get_hex_distance(state.cell, treasure) for treasure in remaining_treasures),
            default=0,
        )

    return estimate_by_distance


def find_route(
    world: World,
    algorithm: Algorithm = Algorithm.A_STAR,
    options: RuleOptions = DEFAULT_OPTIONS,
    heuristic: Heuristic | None = None,
) -> SearchResult:
    """Search for a route that collects every treasure.

    All four algorithms share this loop and differ only in how they order the
    queue. A* and uniform-cost search return the cheapest route.

    Time: O(S x (C + log S)) in the worst case. Each state is explored at most
    once and has at most six moves. Each move costs up to C for the heuristic
    and log S for the queue.
    Space: O(S x (T + E)), as each stored state lists its treasures and effects.

    A better heuristic does not change the worst case. It lowers the number of
    states that are explored in practice.
    """
    started_at = time.perf_counter()
    admissible_heuristic = make_admissible_heuristic(world, options)
    estimate_cost = heuristic or admissible_heuristic
    is_cost_based = algorithm in (Algorithm.A_STAR, Algorithm.UNIFORM_COST)

    def get_priority(state: State, path_cost: float, depth: int) -> float:
        if algorithm is Algorithm.UNIFORM_COST:
            return path_cost
        if algorithm is Algorithm.BREADTH_FIRST:
            return depth
        if algorithm is Algorithm.GREEDY:
            return estimate_cost(state)
        return path_cost + estimate_cost(state)

    start_state = State(world.start_cell)
    path_costs = {start_state: 0.0}
    arrivals: dict[State, tuple[State, Move]] = {}
    closed_states: set[State] = set()
    explored_cells = []
    goal_state = None

    # The counter breaks ties, so the queue never has to compare two states.
    insertion_counter = itertools.count()
    queue = [(get_priority(start_state, 0.0, 0), next(insertion_counter), 0, start_state)]
    peak_queue_size = 1

    # Give up at once if a treasure is walled off from the entry cell.
    if math.isinf(admissible_heuristic(start_state)):
        queue.clear()

    while queue:
        priority, _, depth, state = heapq.heappop(queue)
        if state in closed_states:
            continue
        closed_states.add(state)
        if is_goal(world, state):
            goal_state = state
            break

        explored_cells.append(state.cell)
        logger.debug(
            "explore %d: cell=%s cost=%g priority=%g collected=%d queue=%d",
            len(explored_cells), state.cell, path_costs[state], priority,
            len(state.collected), len(queue),
        )

        for move in get_legal_moves(world, state, options):
            next_state = move.next_state
            if next_state in closed_states or next_state.treasures_lost:
                continue
            path_cost = path_costs[state] + get_move_cost(move, options)
            if next_state in path_costs:
                if not is_cost_based or path_cost >= path_costs[next_state]:
                    continue
            path_costs[next_state] = path_cost
            arrivals[next_state] = (state, move)
            next_priority = get_priority(next_state, path_cost, depth + 1)
            heapq.heappush(
                queue, (next_priority, next(insertion_counter), depth + 1, next_state)
            )
        peak_queue_size = max(peak_queue_size, len(queue))

    return SearchResult(
        algorithm=algorithm,
        options=options,
        is_solved=goal_state is not None,
        moves=_rebuild_moves(arrivals, goal_state),
        explored_cells=tuple(explored_cells),
        peak_queue_size=peak_queue_size,
        runtime_ms=(time.perf_counter() - started_at) * 1000,
    )


def _rebuild_moves(
    arrivals: dict[State, tuple[State, Move]], goal_state: State | None
) -> tuple[Move, ...]:
    """Follow the stored moves back from the goal.

    Time and space: O(K) for a route of K moves.
    """
    moves = []
    state = goal_state
    while state in arrivals:
        state, move = arrivals[state]
        moves.append(move)
    return tuple(reversed(moves))


def count_possible_states(world: World) -> int:
    """Return the limit S = C x 2^(T + E) on the number of states."""
    multiplier_cells = world.cells_of(Tile.TRAP_1, Tile.TRAP_2, Tile.REWARD_1, Tile.REWARD_2)
    return len(world.open_cells) * 2 ** (len(world.treasure_cells) + len(multiplier_cells))


def find_comparison_routes(world: World) -> dict[str, SearchResult]:
    """Solve the map in several ways so that the results can be compared."""
    fewest_steps = RuleOptions(objective="steps")
    no_traps = RuleOptions(avoid_traps=True)
    return {
        "Least energy (A*)": find_route(world),
        "Least energy (uniform-cost)": find_route(world, Algorithm.UNIFORM_COST),
        "Fewest steps (A*)": find_route(world, options=fewest_steps),
        "No traps, least energy (A*)": find_route(world, options=no_traps),
        "Greedy best-first": find_route(world, Algorithm.GREEDY),
        "Fewest moves (breadth-first)": find_route(world, Algorithm.BREADTH_FIRST),
    }
