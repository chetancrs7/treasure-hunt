# Benchmark results

## Algorithms on the assignment map

| Algorithm | Energy | Steps | Moves | States explored | Peak queue | Median time (ms) | Check passed |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Uniform-cost | 6 | 10.5 | 14 | 510 | 451 | 37.0 | yes |
| A* with admissible heuristic | 6 | 10.5 | 14 | 126 | 141 | 14.5 | yes |
| A* with plain hex distance | 6.375 | 10.5 | 14 | 274 | 383 | 27.7 | yes |
| Greedy with admissible heuristic | 7.625 | 11.25 | 21 | 85 | 87 | 9.3 | yes |
| Greedy with plain hex distance | 10.25 | 13.5 | 17 | 628 | 417 | 51.4 | yes |
| Breadth-first | 31 | 21 | 11 | 2472 | 1995 | 99.1 | yes |

## Effect of the rule choices (A*)

| Rule choice | Energy | Steps | Moves | Treasure order |
| --- | --- | --- | --- | --- |
| Least energy, push is free | 6 | 10.5 | 14 | (3, 4) -> (4, 1) -> (7, 3) -> (9, 3) |
| Least energy, push is charged | 7.4375 | 13.25 | 18 | (3, 4) -> (4, 1) -> (7, 3) -> (9, 3) |
| Least energy, no traps | 7.6875 | 16.75 | 23 | (4, 1) -> (7, 3) -> (9, 3) -> (3, 4) |
| Fewest steps, push is free | 7.625 | 10 | 16 | (4, 1) -> (9, 3) -> (7, 3) -> (3, 4) |
| Fewest steps, no traps | 7.875 | 12.75 | 19 | (3, 4) -> (9, 3) -> (7, 3) -> (4, 1) |

## Heuristic estimates along the best route

| Move | Cell | True remaining energy | Admissible estimate | Plain hex distance | Plain distance overestimates |
| --- | --- | --- | --- | --- | --- |
| 0 | (0, 0) | 6 | 2.0625 | 9 | yes |
| 1 | (0, 1) | 5 | 2.0625 | 9 | yes |
| 2 | (1, 2) | 4 | 2 | 8 | yes |
| 3 | (1, 3) | 3 | 1.0625 | 8 | yes |
| 4 | (2, 3) | 2.5 | 1 | 7 | yes |
| 5 | (3, 4) | 2 | 0.9375 | 6 | yes |
| 6 | (4, 3) | 1.5 | 0.875 | 5 | yes |
| 7 | (7, 2) | 1 | 0.375 | 3 | yes |
| 8 | (4, 0) | 0.75 | 0.25 | 5 | yes |
| 9 | (4, 1) | 0.625 | 0.25 | 5 | yes |
| 10 | (5, 2) | 0.5 | 0.25 | 4 | yes |
| 11 | (6, 2) | 0.375 | 0.25 | 3 | yes |
| 12 | (7, 3) | 0.25 | 0.1875 | 2 | yes |
| 13 | (8, 3) | 0.125 | 0.125 | 1 | yes |
| 14 | (9, 3) | 0 | 0 | 0 | no |

## Random maps

100 maps were generated with seed 3206, and 96 of them can be solved.

| Algorithm | Missed the best route | Worst cost ratio |
| --- | --- | --- |
| A* with admissible heuristic | 0 of 96 | 1.00x |
| A* with plain hex distance | 89 of 96 | 2.18x |
| Greedy | 92 of 96 | 3.08x |
| Breadth-first | 94 of 96 | 5.78x |

Median states explored: uniform-cost 1137, A* 287.
