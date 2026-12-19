"""Fastest maze shortest-path solver.

Reads mazes separated by one empty line from /input/<id>.in (or
MAKEFUN_INPUT_DIR / stdin) and writes one answer per maze to
/output/<id>.out (or MAKEFUN_OUTPUT_DIR / stdout): the number of
moves in a shortest S->E path, or -1 when E is unreachable.

Dispatch by size and wall density, measured on the practice mazes
and synthetic families (open, random walls, perfect maze, snake
corridor, barrier, no-path):

* small or wall-dense mazes: bidirectional BFS on the flat byte
  grid, expanding the smaller frontier.  Newlines act as walls, so
  left/right moves never wrap; a tail of wall bytes absorbs the
  up/down moves off the first/last row.  No distance array is
  needed: when a cell expanding from one side first touches a
  cell marked by the other side, that cell's distance from the
  other start equals the other side's current level (otherwise
  the meeting would have been detected when the second side
  marked the expanding cell), so the answer is da + 1 + db.
* sparse large mazes: a capped BFS probe from E first (A*
  degenerates when E sits in a small enclosed pocket), then A*
  with a Manhattan heuristic, capped at 12 * manhattan + 2000
  pops; on cap overflow (barrier shapes) it falls back to the
  bitset BFS.
* mid-density large mazes: bidirectional BFS over Python big-int
  bitsets (one bit per cell, frontier expansion by shifts),
  capped in levels; on overflow it falls back to the cell BFS,
  which bounds the loss on long-corridor mazes.
"""

import os
import sys

# byte -> 0 for open cells ('.', 'S', 'E'), 1 for walls / newlines
_TABLE0 = bytes(0 if c in b".SE" else 1 for c in range(256))
# byte -> 1 for open cells, 0 otherwise (bitset construction)
_TABLE1 = bytes(1 if c in b".SE" else 0 for c in range(256))

# Bit-compression stages: bits at positions 0, 8, 16, ... become
# contiguous.  Stage shifts double from 7; the mask keeps the low
# group of each period.  Masks are cached per power-of-two size.
_MASKS = {}


def _mask(shift, nbytes):
    size = 1
    while size < nbytes:
        size <<= 1
    key = (shift, size)
    v = _MASKS.get(key)
    if v is None:
        if shift == 7:
            pat = b"\x03\x00"
        elif shift == 14:
            pat = b"\x0f\x00\x00\x00"
        else:
            keep = shift // 28
            pat = b"\xff" * keep + b"\x00" * (keep * 7)
        v = int.from_bytes(pat * (size // len(pat) + 1), "little")
        _MASKS[key] = v
    return v


def _cell_bidir(m, st, s, e):
    g = bytearray(m.translate(_TABLE0))
    g += b"\x01" * st  # wall tail absorbs off-grid moves
    g[s] = 2
    g[e] = 3
    fa = [s]
    fb = [e]
    ma, mb = 2, 3
    da = db = 0
    while fa and fb:
        if len(fb) < len(fa):
            fa, fb = fb, fa
            ma, mb = mb, ma
            da, db = db, da
        ans = da + 1 + db
        new = []
        ap = new.append
        for c in fa:
            n = c + 1
            v = g[n]
            if not v:
                g[n] = ma
                ap(n)
            elif v == mb:
                return ans
            n = c - 1
            v = g[n]
            if not v:
                g[n] = ma
                ap(n)
            elif v == mb:
                return ans
            n = c + st
            v = g[n]
            if not v:
                g[n] = ma
                ap(n)
            elif v == mb:
                return ans
            n = c - st
            v = g[n]
            if not v:
                g[n] = ma
                ap(n)
            elif v == mb:
                return ans
        fa = new
        da += 1
    return -1


def _astar(m, st, s, e, cap):
    """A* with Manhattan heuristic; None if the pop cap is exceeded."""
    import heapq

    g = bytearray(m.translate(_TABLE1))
    g += bytes(st)
    er, ec = divmod(e, st)
    sr, sc = divmod(s, st)
    dist = [-1] * len(g)
    dist[s] = 0
    h0 = abs(sr - er) + abs(sc - ec)
    heap = [(h0, 0, s, h0)]
    push = heapq.heappush
    pop = heapq.heappop
    pops = 0
    while heap:
        _f, negd, c, h = pop(heap)
        d = -negd
        if c == e:
            return d
        if d != dist[c]:
            continue
        pops += 1
        if pops > cap:
            return None
        nd = d + 1
        r, cc = divmod(c, st)
        n = c + 1
        if g[n] and (dist[n] < 0 or nd < dist[n]):
            dist[n] = nd
            hn = h - 1 if cc < ec else h + 1
            push(heap, (nd + hn, -nd, n, hn))
        n = c - 1
        if g[n] and (dist[n] < 0 or nd < dist[n]):
            dist[n] = nd
            hn = h - 1 if cc > ec else h + 1
            push(heap, (nd + hn, -nd, n, hn))
        n = c + st
        if g[n] and (dist[n] < 0 or nd < dist[n]):
            dist[n] = nd
            hn = h - 1 if r < er else h + 1
            push(heap, (nd + hn, -nd, n, hn))
        n = c - st
        if g[n] and (dist[n] < 0 or nd < dist[n]):
            dist[n] = nd
            hn = h - 1 if r > er else h + 1
            push(heap, (nd + hn, -nd, n, hn))
    return -1


def _bitset_bidir(m, st, s, e, cap_levels):
    """Bidirectional BFS on big-int bitsets; None if level cap hit."""
    n = len(m)
    x = int.from_bytes(m.translate(_TABLE1), "little")
    shift = 7
    while shift < n * 8:
        x = (x | (x >> shift)) & _mask(shift, n)
        shift <<= 1
    openb = x
    fa = 1 << s
    fb = 1 << e
    va = fa
    vb = fb
    ra = openb ^ fa
    rb = openb ^ fb
    da = db = 0
    while fa and fb:
        if da + db > cap_levels:
            return None
        na = ((fa << 1) | (fa >> 1) | (fa << st) | (fa >> st)) & ra
        da += 1
        if na & vb:
            return da + db
        va |= na
        ra ^= na
        fa = na
        if not fa:
            break
        nb = ((fb << 1) | (fb >> 1) | (fb << st) | (fb >> st)) & rb
        db += 1
        if nb & va:
            return da + db
        vb |= nb
        rb ^= nb
        fb = nb
    return -1


def _e_pocket_probe(m, st, s, e, limit=3000):
    """BFS from E, giving up after `limit` cells.

    A* degenerates when E sits in a small enclosed pocket (it
    explores the whole reachable grid before concluding -1), while
    a search from E dies immediately.  Returns the exact answer
    when the pocket is small (or S is reached), else None.
    """
    g = bytearray(m.translate(_TABLE0))
    g += b"\x01" * st
    g[e] = 2
    frontier = [e]
    dist = 0
    seen = 1
    while frontier:
        dist += 1
        new = []
        ap = new.append
        for c in frontier:
            n = c + 1
            if not g[n]:
                if n == s:
                    return dist
                g[n] = 2
                ap(n)
            n = c - 1
            if not g[n]:
                if n == s:
                    return dist
                g[n] = 2
                ap(n)
            n = c + st
            if not g[n]:
                if n == s:
                    return dist
                g[n] = 2
                ap(n)
            n = c - st
            if not g[n]:
                if n == s:
                    return dist
                g[n] = 2
                ap(n)
        seen += len(new)
        if seen > limit:
            return None
        frontier = new
    return -1


def solve(m):
    nl = m.find(10)
    w = nl if nl >= 0 else len(m)
    st = w + 1
    s = m.find(83)
    e = m.find(69)
    n = len(m)
    if n >= 12000:
        walls = m.count(35)
        if walls * 100 < 34 * n:
            sr, sc = divmod(s, st)
            er, ec = divmod(e, st)
            manh = abs(sr - er) + abs(sc - ec)
            if walls * 100 < 22 * n:
                r = _e_pocket_probe(m, st, s, e)
                if r is not None:
                    return r
                r = _astar(m, st, s, e, 12 * manh + 2000)
                if r is not None:
                    return r
                r = _bitset_bidir(m, st, s, e, 900)
                if r is not None:
                    return r
            else:
                r = _bitset_bidir(m, st, s, e, max(500, manh))
                if r is not None:
                    return r
    return _cell_bidir(m, st, s, e)


def run(data):
    if b"\r" in data:
        data = data.replace(b"\r\n", b"\n").replace(b"\r", b"\n")
    data = data.strip(b"\n")
    if not data:
        return b""
    out = [str(solve(m)) for m in data.split(b"\n\n")]
    return ("\n".join(out) + "\n").encode()


def main():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR") or "/input"
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    names = []
    if os.path.isdir(in_dir):
        names = sorted(f for f in os.listdir(in_dir) if f.endswith(".in"))
    if names:
        os.makedirs(out_dir, exist_ok=True)
        for name in names:
            with open(os.path.join(in_dir, name), "rb") as fh:
                data = fh.read()
            with open(os.path.join(out_dir, name[:-3] + ".out"), "wb") as fh:
                fh.write(run(data))
    else:
        sys.stdout.buffer.write(run(sys.stdin.buffer.read()))


if __name__ == "__main__":
    main()
