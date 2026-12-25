# How the search scales

Each row is the median of 15 random maps (seed 3206). The same maps are used in every row, with items added one group at a time. Every map has 10 x 6 cells, 9 obstacles, 2 Trap 3 cells and 1 Trap 4 cell.

## More treasures, with 7 traps and rewards

| Treasures | Possible states (S) | Uniform-cost explored | A* explored | Uniform-cost time (ms) | A* time (ms) |
| --- | --- | --- | --- | --- | --- |
| 1 | 13,056 | 41 | 18 | 1.9 | 1.5 |
| 2 | 26,112 | 205 | 66 | 7.8 | 3.7 |
| 3 | 52,224 | 529 | 162 | 23.3 | 9.7 |
| 4 | 104,448 | 1,101 | 328 | 43.5 | 16.6 |
| 5 | 208,896 | 1,906 | 468 | 80.6 | 23.6 |
| 6 | 417,792 | 3,432 | 875 | 145.0 | 37.9 |
| 7 | 835,584 | 5,826 | 1,406 | 251.3 | 77.1 |
| 8 | 1,671,168 | 10,944 | 2,579 | 542.4 | 141.0 |

Average growth for each one added: uniform-cost 2.22x, A* 2.03x. The limit S doubles each time.

## More traps and rewards, with 4 treasures

These are the traps and rewards that change a multiplier: Trap 1, Trap 2, Reward 1 and Reward 2.

| Traps and rewards | Possible states (S) | Uniform-cost explored | A* explored | Uniform-cost time (ms) | A* time (ms) |
| --- | --- | --- | --- | --- | --- |
| 0 | 816 | 353 | 110 | 14.2 | 7.5 |
| 2 | 3,264 | 588 | 187 | 20.8 | 9.3 |
| 4 | 13,056 | 722 | 235 | 26.0 | 13.1 |
| 6 | 52,224 | 953 | 271 | 35.3 | 15.4 |
| 8 | 208,896 | 1,124 | 280 | 45.0 | 16.4 |
| 10 | 835,584 | 1,551 | 308 | 63.9 | 19.9 |
| 12 | 3,342,336 | 1,442 | 318 | 62.8 | 21.7 |

Average growth for each one added: uniform-cost 1.12x, A* 1.09x. The limit S doubles each time.
