#!/usr/bin/env python3
"""Fast exact shortest-path solver for batches of grid mazes.

Strategy
--------
Each maze is packed into one Python big integer: one bit per cell, with a
permanently-zero padding bit at the left of every row so that horizontal
shifts can never wrap into the neighbouring row.  A whole BFS level is then
expanded with four big-integer shifts and a mask, i.e. the frontier work is
done by C loops over machine words instead of per-cell Python code.  Rows are
converted with bytes.translate (wall -> '0', open -> '1') plus int(..., 2),
both C-speed.

Two cheap special cases are handled before / during that search:
  * a maze with no walls at all is answered by Manhattan distance;
  * if, after 64 (or 256) levels in a large maze, the frontier is still at
    most two cells wide, the maze is a winding corridor where per-cell BFS
    beats shifting a multi-kilobit integer thousands of times, so the search
    switches to a plain cell BFS on a padded bytearray, continuing from the
    current frontier at the current distance.

The search starts from whichever of S/E has fewer open neighbours (the
distance is symmetric), which makes an isolated endpoint answer -1 at once.

I/O: in grading, the batch is the only file in /input/<id>.in and answers go
to /output/<id>.out.  When /input has no file, stdin/stdout are used instead
(the public sample check).
"""

import os
import sys

# '#' -> '0'; '.', 'S', 'E' -> '1'.  Other bytes never occur in a row.
_TABLE = bytes.maketrans(b"#.SE", b"0111")


def _cell_bfs(rows, r_count, c_count, frontier_bits, visited_mask, width, dist, target_rc):
    """Continue BFS cell by cell after a corridor switch.

    frontier_bits / visited_mask are in the packed-bit layout (row segment
    width = c_count + 1, first column is the segment's highest used bit).
    Returns the exact distance to the target, or -1.
    """
    padded = c_count + 2
    grid = bytearray(b"#" * padded + b"#" + b"##".join(rows) + b"#" + b"#" * padded)
    target = (target_rc[0] + 1) * padded + target_rc[1] + 1

    def to_index(bit_pos):
        seg, off = divmod(bit_pos, width)
        row = r_count - 1 - seg
        col = c_count - 1 - off
        return (row + 1) * padded + col + 1

    # Mark every already-visited cell as a wall.  The switch only happens
    # early, while this set is still small.
    rest = visited_mask
    while rest:
        low = rest & -rest
        grid[to_index(low.bit_length() - 1)] = 35  # '#'
        rest ^= low

    frontier = []
    rest = frontier_bits
    while rest:
        low = rest & -rest
        frontier.append(to_index(low.bit_length() - 1))
        rest ^= low

    while frontier:
        dist += 1
        nxt = []
        append = nxt.append
        for cell in frontier:
            for nb in (cell - 1, cell + 1, cell - padded, cell + padded):
                if grid[nb] != 35:
                    if nb == target:
                        return dist
                    grid[nb] = 35
                    append(nb)
        frontier = nxt
    return -1


def _degree(rows, r, c, r_count, c_count):
    deg = 0
    if r > 0 and rows[r - 1][c] != 35:
        deg += 1
    if r + 1 < r_count and rows[r + 1][c] != 35:
        deg += 1
    if c > 0 and rows[r][c - 1] != 35:
        deg += 1
    if c + 1 < c_count and rows[r][c + 1] != 35:
        deg += 1
    return deg


def _solve_one(r_count, c_count, rows):
    width = c_count + 1  # one padding bit per row segment
    full_row = (1 << c_count) - 1
    mask = 0
    has_wall = False
    start_rc = None
    end_rc = None
    table = _TABLE
    for r, row in enumerate(rows):
        bits = int(row.translate(table), 2)
        if bits != full_row:
            has_wall = True
        mask = (mask << width) | bits
        if start_rc is None:
            c = row.find(83)  # 'S'
            if c >= 0:
                start_rc = (r, c)
        if end_rc is None:
            c = row.find(69)  # 'E'
            if c >= 0:
                end_rc = (r, c)

    (sr, sc), (er, ec) = start_rc, end_rc
    if not has_wall:
        return abs(sr - er) + abs(sc - ec)

    # Start from the endpoint with fewer open neighbours.
    s_deg = _degree(rows, sr, sc, r_count, c_count)
    e_deg = _degree(rows, er, ec, r_count, c_count)
    if s_deg == 0 or e_deg == 0:
        return -1
    if e_deg < s_deg:
        sr, sc, er, ec = er, ec, sr, sc

    start_bit = 1 << ((r_count - 1 - sr) * width + (c_count - 1 - sc))
    target_bit = 1 << ((r_count - 1 - er) * width + (c_count - 1 - ec))
    frontier = start_bit
    unvisited = mask ^ start_bit
    dist = 0
    large = r_count * c_count >= 10000
    while frontier:
        dist += 1
        frontier = (
            (frontier << 1) | (frontier >> 1) | (frontier << width) | (frontier >> width)
        ) & unvisited
        if frontier & target_bit:
            return dist
        unvisited ^= frontier
        if large and frontier and (dist == 64 or dist == 256) and frontier.bit_count() <= 2:
            # Winding corridor: finish cell by cell.  Visited = mask ^ unvisited.
            return _cell_bfs(
                rows, r_count, c_count, frontier, mask ^ unvisited, width, dist, (er, ec)
            )
    return -1


def solve(data):
    tokens = data.split()
    if not tokens:
        return b""
    total = int(tokens[0])
    pos = 1
    answers = []
    append = answers.append
    for _ in range(total):
        r_count = int(tokens[pos])
        c_count = int(tokens[pos + 1])
        pos += 2
        rows = tokens[pos:pos + r_count]
        pos += r_count
        append(str(_solve_one(r_count, c_count, rows)))
    return ("\n".join(answers) + "\n").encode()


def main():
    in_dir = "/input"
    try:
        names = [n for n in os.listdir(in_dir) if n.endswith(".in")]
    except OSError:
        names = []
    if names:
        name = sorted(names)[0]
        with open(os.path.join(in_dir, name), "rb") as fh:
            data = fh.read()
        result = solve(data)
        os.makedirs("/output", exist_ok=True)
        with open(os.path.join("/output", name[:-3] + ".out"), "wb") as fh:
            fh.write(result)
    else:
        result = solve(sys.stdin.buffer.read())
        sys.stdout.buffer.write(result)


if __name__ == "__main__":
    main()
