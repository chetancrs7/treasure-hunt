"""Solve the treasure hunt, print the route and show it in an animated window."""

from __future__ import annotations

import argparse
import logging
import sys

from hunt.checker import check_result
from hunt.search import find_comparison_routes, find_route
from hunt.text_output import (
    format_comparison,
    format_heading,
    format_map,
    format_rules,
    format_solution,
)
from hunt.world import DEFAULT_MAP_PATH, MapError, World, load_world


def parse_arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--map", default=DEFAULT_MAP_PATH, help="map file to solve")
    parser.add_argument(
        "--no-window", action="store_true", help="print the solution without the animation"
    )
    parser.add_argument("--debug", action="store_true", help="log every state that is explored")
    return parser.parse_args()


def show_animation(world: World, routes: dict) -> None:
    """Open the animation, or explain why it is unavailable."""
    try:
        import tkinter

        from hunt.viewer import show_viewer
    except ImportError:
        print("\nThe animation needs Tkinter, which this Python does not include.")
        return
    print("\nThe animation is open in a separate window. Close it to finish.", flush=True)
    try:
        show_viewer(world, routes)
    except tkinter.TclError as error:
        print(f"The animation window could not be opened: {error}")


def main() -> int:
    arguments = parse_arguments()
    if arguments.debug:
        logging.basicConfig(level=logging.DEBUG, format="%(message)s")

    try:
        world = load_world(arguments.map)
    except MapError as error:
        print(f"Map error: {error}", file=sys.stderr)
        return 2

    result = find_route(world)
    print("TREASURE HUNT IN A VIRTUAL WORLD")
    print(format_heading("Map"))
    print("T1 to T4 are traps, R1 and R2 are rewards, Gem is a treasure, #### is an obstacle.\n")
    print(format_map(world))
    print(format_heading("Rules used"))
    print(format_rules(result.options))

    if not result.is_solved:
        print(format_heading("Result"))
        print(f"  No route collects every treasure. States explored: {result.explored_count}")
        return 0

    print(format_solution(world, result, check_result(world, result)))
    routes = find_comparison_routes(world)
    print(format_heading("Comparison with other routes"))
    print(format_comparison(routes))

    if not arguments.no_window:
        show_animation(world, routes)
    return 0


if __name__ == "__main__":
    sys.exit(main())
