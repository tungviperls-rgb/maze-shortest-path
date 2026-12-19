[![make.fun · u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447](https://make.fun/badge/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447.svg)](https://make.fun/bounty/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447?utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447)
[![rank](https://make.fun/badge/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447/tungviperls-rgb/maze-shortest-path/rank.svg)](https://make.fun/bounty/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447)
[![reward](https://make.fun/badge/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447/tungviperls-rgb/maze-shortest-path/reward.svg)](https://make.fun/bounty/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447?utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447)

# Fastest Python 3.13 Maze Shortest-Path Solver

Reads mazes separated by one empty line from `/input/<id>.in` and writes one
answer per maze to `/output/<id>.out`: the number of moves in a shortest
S→E path, or -1 when E is unreachable.

The solver dispatches by maze size and wall density, measured on the
practice mazes and synthetic families (open grid, random walls, perfect
maze, snake corridor, barrier, no-path):

- **Small or wall-dense mazes** — bidirectional BFS on the flat byte grid,
  expanding the smaller frontier. Newlines act as walls so left/right moves
  never wrap, and a tail of wall bytes absorbs off-grid moves. No distance
  array is needed: at the first meeting between the two searches, the
  touched cell's distance from the other start equals that side's current
  level, so the answer is `da + 1 + db`.
- **Sparse large mazes** — A* with a Manhattan heuristic, capped in pops;
  on cap overflow (barrier / no-path shapes where A* degenerates) it falls
  back to the bitset BFS.
- **Mid-density large mazes** — bidirectional BFS over Python big-int
  bitsets (one bit per cell, frontier expansion by shifts), capped in
  levels with a cell-BFS fallback that bounds the loss on long corridors.

Competition: https://make.fun/bounty/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447
