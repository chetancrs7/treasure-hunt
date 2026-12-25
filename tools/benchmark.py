"""Measure the algorithms and save comparison tables for the report."""

from __future__ import annotations

import random
import statistics
import sys
from pathlib import Path

PROJECT_FOLDER = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_FOLDER))

from hunt.checker import check_result
from hunt.rules import RuleOptions, State
from hunt.search import (
    Algorithm,
    find_route,
    make_admissible_heuristic,
    make_plain_distance_heuristic,
)
from hunt.text_output import format_number
from hunt.world import World, create_random_world, load_world

OUTPUT_PATH = PROJECT_FOLDER / "output" / "benchmark_results.md"
TIMING_REPEAT_COUNT = 5
RANDOM_MAP_COUNT = 100
RANDOM_SEED = 3206


def format_markdown_table(headers: list[str], rows: list[list[object]]) -> str:
    lines = [headers, ["---"] * len(headers), *rows]
    return "\n".join("| " + " | ".join(str(value) for value in line) + " |" for line in lines)


def compare_algorithms(world: World) -> str:
    plain_distance = make_plain_distance_heuristic(world)
    cases = [
        ("Uniform-cost", Algorithm.UNIFORM_COST, None),
        ("A* with admissible heuristic", Algorithm.A_STAR, None),
        ("A* with plain hex distance", Algorithm.A_STAR, plain_distance),
        ("Greedy with admissible heuristic", Algorithm.GREEDY, None),
        ("Greedy with plain hex distance", Algorithm.GREEDY, plain_distance),
        ("Breadth-first", Algorithm.BREADTH_FIRST, None),
    ]
    rows = []
    for name, algorithm, heuristic in cases:
        results = [
            find_route(world, algorithm, heuristic=heuristic) for _ in range(TIMING_REPEAT_COUNT)
        ]
        result = results[0]
        rows.append(
            [
                name,
                format_number(result.total_energy),
                format_number(result.total_steps),
                len(result.moves),
                result.explored_count,
                result.peak_queue_size,
                f"{statistics.median(item.runtime_ms for item in results):.1f}",
                "yes" if check_result(world, result).is_valid else "NO",
            ]
        )
    return format_markdown_table(
        [
            "Algorithm", "Energy", "Steps", "Moves", "States explored", "Peak queue",
            "Median time (ms)", "Check passed",
        ],
        rows,
    )


def compare_rule_choices(world: World) -> str:
    cases = [
        ("Least energy, push is free", RuleOptions()),
        ("Least energy, push is charged", RuleOptions(charge_for_push=True)),
        ("Least energy, no traps", RuleOptions(avoid_traps=True)),
        ("Fewest steps, push is free", RuleOptions(objective="steps")),
        ("Fewest steps, no traps", RuleOptions(objective="steps", avoid_traps=True)),
    ]
    rows = []
    for name, options in cases:
        result = find_route(world, options=options)
        rows.append(
            [
                name,
                format_number(result.total_energy),
                format_number(result.total_steps),
                len(result.moves),
                " -> ".join(str(cell) for cell in result.treasure_order),
            ]
        )
    headers = ["Rule choice", "Energy", "Steps", "Moves", "Treasure order"]
    return format_markdown_table(headers, rows)


def audit_heuristics(world: World) -> str:
    """Compare each estimate with the true remaining cost along the best route."""
    result = find_route(world)
    admissible = make_admissible_heuristic(world)
    plain_distance = make_plain_distance_heuristic(world)
    remaining_energy = result.total_energy
    states = [State(world.start_cell), *(move.next_state for move in result.moves)]
    move_energies = [0.0, *(move.energy for move in result.moves)]
    rows = []
    for move_number, (state, move_energy) in enumerate(zip(states, move_energies)):
        remaining_energy -= move_energy
        plain_estimate = plain_distance(state)
        rows.append(
            [
                move_number,
                state.cell,
                format_number(remaining_energy),
                format_number(admissible(state)),
                format_number(plain_estimate),
                "yes" if plain_estimate > remaining_energy else "no",
            ]
        )
    return format_markdown_table(
        [
            "Move", "Cell", "True remaining energy", "Admissible estimate", "Plain hex distance",
            "Plain distance overestimates",
        ],
        rows,
    )


def compare_on_random_maps() -> str:
    random_source = random.Random(RANDOM_SEED)
    names = [
        "A* with admissible heuristic", "A* with plain hex distance", "Greedy", "Breadth-first",
    ]
    miss_counts = dict.fromkeys(names, 0)
    worst_ratios = dict.fromkeys(names, 1.0)
    explored_counts = {"Uniform-cost": [], names[0]: []}
    solved_count = 0
    for _ in range(RANDOM_MAP_COUNT):
        world = create_random_world(random_source)
        best = find_route(world, Algorithm.UNIFORM_COST)
        if not best.is_solved:
            continue
        solved_count += 1
        results = {
            names[0]: find_route(world),
            names[1]: find_route(world, heuristic=make_plain_distance_heuristic(world)),
            names[2]: find_route(world, Algorithm.GREEDY),
            names[3]: find_route(world, Algorithm.BREADTH_FIRST),
        }
        explored_counts["Uniform-cost"].append(best.explored_count)
        explored_counts[names[0]].append(results[names[0]].explored_count)
        for name, result in results.items():
            if result.total_energy > best.total_energy:
                miss_counts[name] += 1
                worst_ratios[name] = max(
                    worst_ratios[name], result.total_energy / best.total_energy
                )
    rows = [
        [name, f"{miss_counts[name]} of {solved_count}", f"{worst_ratios[name]:.2f}x"]
        for name in names
    ]
    medians = {name: statistics.median(counts) for name, counts in explored_counts.items()}
    return (
        f"{RANDOM_MAP_COUNT} maps were generated with seed {RANDOM_SEED}, "
        f"and {solved_count} of them can be solved.\n\n"
        + format_markdown_table(["Algorithm", "Missed the best route", "Worst cost ratio"], rows)
        + f"\n\nMedian states explored: uniform-cost {medians['Uniform-cost']:g}, "
        f"A* {medians[names[0]]:g}."
    )


def main() -> None:
    world = load_world()
    sections = [
        ("Algorithms on the assignment map", compare_algorithms(world)),
        ("Effect of the rule choices (A*)", compare_rule_choices(world)),
        ("Heuristic estimates along the best route", audit_heuristics(world)),
        ("Random maps", compare_on_random_maps()),
    ]
    text = "# Benchmark results\n\n" + "\n\n".join(
        f"## {title}\n\n{content}" for title, content in sections
    )
    OUTPUT_PATH.parent.mkdir(exist_ok=True)
    OUTPUT_PATH.write_text(text + "\n", encoding="utf-8")
    print(text)
    print(f"\nSaved to {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
