"""Fastest maze shortest-path solver.

Reads mazes from /input/<id>.in (several mazes separated by one empty
line) and writes one answer per maze to /output/<id>.out: the number of
moves in a shortest S->E path, or -1 when E is unreachable.

Bidirectional breadth-first search, one whole level at a time, always
expanding the smaller frontier.  The grid is a single bytearray built
straight from the input bytes: a translate table maps '.'/'S'/'E' to 1
(open) and everything else -- '#' and the newline at each row's end --
to 0 (wall), so the newline column itself is the right-hand wall and
the stride is cols + 1.  One zero row padded on top and one below
close the remaining edges, so no neighbour step ever needs a bounds
test or wraps around.  Visited marks live in the grid itself (2 =
reached from S, 3 = reached from E), making every neighbour check a
single byte read, and each open cell is touched at most once.

The first time an expansion touches a cell the other side reached, the
answer is dist_a + dist_b + 1 (the two frontier distances plus the
connecting move): any shorter path would already hold a cell reached
from both ends, which the marking check would have caught when the
second side tried to claim it.  Expanding the smaller frontier keeps
open grids cheap (the two searches meet after covering a fraction of
the cells a one-way search would), while narrow mazes -- perfect
mazes, serpentines, dense walls -- stay linear in their open cells
because their frontiers never grow.  A maze with no walls at all is
answered directly by the Manhattan distance.
"""

import os
import sys

# '.'/'S'/'E' -> 1 (open); '#' and '\n' -> 0 (wall).
_t = bytearray(256)
_t[46] = 1
_t[69] = 1
_t[83] = 1
TABLE = bytes(_t)


def solve(maze):
    """Answer one maze given as bytes of LF-joined rows."""
    nl = maze.find(b"\n")
    cols = nl if nl >= 0 else len(maze)
    s_idx = maze.find(b"S")
    e_idx = maze.find(b"E")
    if b"#" not in maze:
        sr, sc = divmod(s_idx, cols + 1)
        er, ec = divmod(e_idx, cols + 1)
        return abs(sr - er) + abs(sc - ec)
    w = cols + 1
    g = bytearray(w)
    g += maze.translate(TABLE)
    g += bytes(w)
    start = s_idx + w
    goal = e_idx + w
    g[start] = 2
    g[goal] = 3
    front_a = [start]
    front_b = [goal]
    dist_a = 0
    dist_b = 0
    mark_a = 2
    mark_b = 3
    while front_a and front_b:
        if len(front_a) > len(front_b):
            front_a, front_b = front_b, front_a
            dist_a, dist_b = dist_b, dist_a
            mark_a, mark_b = mark_b, mark_a
        nxt = []
        append = nxt.append
        for p in front_a:
            n = p - 1
            v = g[n]
            if v == 1:
                g[n] = mark_a
                append(n)
            elif v == mark_b:
                return dist_a + dist_b + 1
            n = p + 1
            v = g[n]
            if v == 1:
                g[n] = mark_a
                append(n)
            elif v == mark_b:
                return dist_a + dist_b + 1
            n = p - w
            v = g[n]
            if v == 1:
                g[n] = mark_a
                append(n)
            elif v == mark_b:
                return dist_a + dist_b + 1
            n = p + w
            v = g[n]
            if v == 1:
                g[n] = mark_a
                append(n)
            elif v == mark_b:
                return dist_a + dist_b + 1
        front_a = nxt
        dist_a += 1
    return -1


def main():
    try:
        name = os.listdir("/input")[0]
    except (OSError, IndexError):
        data = sys.stdin.buffer.read()
        out = None
    else:
        with open("/input/" + name, "rb") as fh:
            data = fh.read()
        out = "/output/" + (name[:-3] + ".out" if name.endswith(".in")
                            else name + ".out")
    answers = [str(solve(maze)) for maze in data.strip(b"\n").split(b"\n\n")]
    text = "\n".join(answers) + "\n"
    if out is None:
        sys.stdout.write(text)
    else:
        with open(out, "w") as fh:
            fh.write(text)


if __name__ == "__main__":
    main()
