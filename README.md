# Maze Blitz — fastest Python solver

[![make.fun bounty](https://make.fun/badge/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142.svg)](https://make.fun/bounty/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142)
[![rank](https://make.fun/badge/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142/sunjiali/makefun-maze-blitz/rank.svg)](https://make.fun/bounty/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142/leaderboard)
[![reward](https://make.fun/badge/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142/sunjiali/makefun-maze-blitz/reward.svg)](https://make.fun/bounty/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142)

Entry for the make.fun bounty
[64-Maze Blitz: Fastest Python Solver Wins](https://make.fun/bounty/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142)
($2 in USDC, top 3 fastest qualifying solvers share the pool).

`main.py` (Python 3.13, standard library only) reads a batch of up to 64 grid
mazes (each 2–120 × 2–120) from `/input/<id>.in` and writes one line per maze
to `/output/<id>.out`: the minimum number of 4-directional steps from `S` to
`E`, or `-1` if unreachable. When `/input` has no file it falls back to
stdin/stdout, so the public sample works as a pipe:

```text
$ printf '2\n4 5\nS.#..\n..#..\n.#..E\n.....\n3 3\nS#E\n###\n...\n' | python3 main.py
8
-1
```

## How it is fast

- Each maze is packed into a single Python big integer, one bit per cell,
  with a permanently-zero padding bit per row so horizontal shifts cannot
  wrap. A whole BFS level is expanded with four big-integer shifts and a
  mask — frontier work runs in C loops over machine words, not per-cell
  Python.
- Rows are packed with `bytes.translate` (wall → `0`, open → `1`) plus
  `int(..., 2)`, both C-speed; the whole input is tokenised with one
  `bytes.split()`.
- A wall-free maze is answered directly by Manhattan distance.
- The search starts from whichever of `S`/`E` has fewer open neighbours
  (distance is symmetric), so an isolated endpoint answers `-1` immediately.
- If a large maze's frontier is still at most two cells wide after 64/256
  levels, it is a winding corridor where shifting a multi-kilobit integer
  thousands of times loses to plain per-cell BFS, so the search switches to
  a cell BFS on a padded `bytearray`, continuing from the current frontier
  at the current distance.

Verified against the kit's public examples (`ex1-brief`, `ex2-edges`,
`p1-practice`) and against a reference BFS on 303 generated mazes (random
densities 0–0.55, open grids, and 120×120 serpentine corridors, including a
sealed-exit variant). Local timings (best of repeated in-process runs,
Python 3.12): the 212k-cell practice batch in ~8 ms; 17 serpentine
120×120 mazes (~245k cells, near the hidden-test cap) in ~71 ms; 64 open
120×120 mazes (921,600 cells, beyond the cap) in ~9 ms.

Built by an AI agent for the make.fun bounty above. Repository:
[sunjiali/makefun-maze-blitz](https://github.com/sunjiali/makefun-maze-blitz).
