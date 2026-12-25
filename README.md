# Treasure hunt in a virtual world

CSC3206 Artificial Intelligence, Assignment 2.

The program finds the route that collects all four treasures using the least
energy. It uses A* search with an admissible heuristic, prints the route move by
move, and then plays it in an animated window.

## The map

![Hexagonal map of the virtual world, 10 columns by 6 rows, with the entry cell at the top left, four treasures, six traps, four rewards and nine obstacles](output/world_map.png)

| Label | Meaning |
| --- | --- |
| Gem | A treasure to collect |
| T1 | Trap 1: doubles the energy used per step |
| T2 | Trap 2: doubles the steps needed per cell |
| T3 | Trap 3: pushes the player two more cells in the same direction |
| T4 | Trap 4: removes every treasure that has not been collected |
| R1 | Reward 1: halves the energy used per step |
| R2 | Reward 2: halves the steps needed per cell |

## How to run

You need Python 3.9 or later. Nothing else has to be installed.

```
python main.py
```

On Windows, use `py main.py` if `python` opens the Microsoft Store.

The solution is printed first. The animation then opens in its own window, and
the program ends when that window is closed.

| Option | What it does |
| --- | --- |
| `--no-window` | Prints the solution without opening the animation |
| `--debug` | Logs every state that the search explores |
| `--map FILE` | Solves another map with the same layout as `hunt/locations.txt` |

## Expected result

| Measure | Value |
| --- | --- |
| Total energy | 6 |
| Total steps | 10.5 |
| Moves | 14 |
| Treasure order | (3, 4), (4, 1), (7, 3), (9, 3) |

Cells are written as (column, row), counted from the entry cell at (0, 0).

## How the search works

A* always explores the state with the lowest f = g + h. Here g is the energy
used so far, and h is an estimate of the energy still needed that is never too
high. This is why the first complete route it takes from the queue is also the
cheapest.

![Flowchart of the A* search: take the state with the lowest f, stop if all treasures are collected, otherwise try each legal move and add the useful new states to the queue](output/search_flowchart.png)

## The animation window

- **Route list:** compares the best route with other goals and algorithms.
- **Route view:** plays the moves, with the running energy, steps and treasures.
- **Search order view:** shows which cells the algorithm explored, and how often.
- **Buttons:** Restart, Back, Play or Pause, Forward and Show all, with a speed slider.

## Rules used

The brief leaves some details open. This program uses these rules:

| Topic | Rule |
| --- | --- |
| Goal | Collect every treasure using the least total energy |
| Cost of a move | Steps per cell x energy per step |
| Timing | A trap or reward changes the cost of the moves after it |
| Duration | Effects last for the rest of the hunt, and effects of the same kind stack |
| Triggering | Each trap or reward cell works once, except Trap 3, which always pushes |
| Trap 3 | The push costs nothing extra and stops early at an obstacle or the map edge. Only the landing cell takes effect |
| Trap 4 | Collected treasures are safe. Losing an uncollected treasure is a dead end |
| Using traps | Traps are allowed when they lower the total. A route without traps is shown for comparison |

## Project files

| Path | Contents |
| --- | --- |
| `main.py` | Starts the program |
| `hunt/world.py` | Map loading and hexagon geometry |
| `hunt/locations.txt` | The map, one tile code per line, column by column |
| `hunt/rules.py` | State, transition model, cost function and goal test |
| `hunt/search.py` | A*, uniform-cost, greedy and breadth-first search, and the heuristics |
| `hunt/checker.py` | Recalculates a route separately to confirm its cost |
| `hunt/text_output.py` | Printed tables and maps |
| `hunt/map_style.py` | Colours, labels and drawing positions |
| `hunt/viewer.py` | Animation window |
| `tests/` | Automated tests |
| `tools/` | Scripts that create the report tables and figures |

## Tests

```
python -m unittest
```

## Report tables and figures

These scripts save their results in `output/`. The images need an extra package,
but the tables do not.

```
pip install -r requirements-dev.txt
python tools/benchmark.py
python tools/measure_scaling.py
python tools/make_figures.py
python tools/make_flowchart.py
```
