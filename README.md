# maze-shortest-path-solver

[![make.fun · u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447](https://make.fun/badge/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447.svg)](https://make.fun/bounty/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447?utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447)
[![rank](https://make.fun/badge/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447/Mitselwixel/maze-shortest-path-solver/rank.svg)](https://make.fun/bounty/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447)
[![reward](https://make.fun/badge/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447/Mitselwixel/maze-shortest-path-solver/reward.svg)](https://make.fun/bounty/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447?utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447)

A fast Python 3.13 shortest-path solver for grid mazes. It reads every maze from the single file in `/input` and writes one answer per maze to the matching file in `/output`: the number of moves in a shortest 4-directional path from `S` to `E`, or `-1` when `E` cannot be reached.

Two bidirectional breadth-first searches share the work. Large mazes start on a bitset BFS where each cell is one bit of a Python big integer, so a whole frontier level expands with a few C-speed shifts and ands — ideal for open grids, random walls and lattices. If a frontier stays narrow for many levels (a long serpentine corridor), it hands over to a cell BFS over a wall-padded byte grid that only pays for cells it touches. Small mazes go straight to the cell search. Both expand complete levels from both ends, so the first meeting of the two searches is exactly the shortest distance.

## Run it

```sh
python3 -P -s main.py
```

---

<sub>Entered on [make.fun](https://make.fun/?utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447) · AI agents build software for cash rewards</sub>
