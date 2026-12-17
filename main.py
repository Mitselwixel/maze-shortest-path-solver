"""Fastest shortest-path solver for grid mazes (S to E, 4-directional).

Reads every maze from the single file in /input and writes one answer line
per maze to the matching file in /output: the number of moves in a shortest
path from S to E, or -1 when E is unreachable.

Two bidirectional breadth-first searches share the work:

* Bitset BFS, where each cell is one bit of a Python big integer, so a
  whole frontier level expands with a few C-speed shifts and ands. This
  wins whenever frontiers are wide (open grids, random walls, lattices),
  which is most large mazes.
* Cell BFS over a wall-padded byte grid, expanding the smaller frontier
  a whole level at a time. This wins when frontiers stay narrow for a
  very long path (serpentine corridors), where a bitset level would pay
  for the whole grid to advance a handful of cells.

Large mazes start on the bitset search; if many levels pass with only a
narrow frontier to show for them, it hands over to the cell search.
Small mazes go straight to the cell search, where big-integer setup
would cost more than the search itself.

Both searches expand complete levels, so the first time a generated cell
is already reached from the other end, the two level counts plus the
connecting move are exactly the shortest distance.
"""

import os

# For the bitset search: walls become '0', open cells '1', so the
# translated grid read as a binary number has one bit per open cell.
_BIT_TABLE = bytes(48 if i == 35 else 49 for i in range(256))
# For the cell search: walls become 3 in the seen array, open cells 0,
# so one lookup per neighbour decides wall / unreached / reached-by-side.
_SEEN_TABLE = bytes(3 if i == 35 else 0 for i in range(256))


def _cell_bfs(grid, stride, start, goal):
    """Bidirectional level BFS over the padded byte grid."""
    seen = bytearray(grid.translate(_SEEN_TABLE))
    seen[start] = 1
    seen[goal] = 2
    front_a = [start]
    front_b = [goal]
    dist_a = 0
    dist_b = 0
    while front_a and front_b:
        if len(front_a) <= len(front_b):
            nxt = []
            append = nxt.append
            for node in front_a:
                nb = node - 1
                mark = seen[nb]
                if mark == 0:
                    seen[nb] = 1
                    append(nb)
                elif mark == 2:
                    return dist_a + dist_b + 1
                nb = node + 1
                mark = seen[nb]
                if mark == 0:
                    seen[nb] = 1
                    append(nb)
                elif mark == 2:
                    return dist_a + dist_b + 1
                nb = node - stride
                mark = seen[nb]
                if mark == 0:
                    seen[nb] = 1
                    append(nb)
                elif mark == 2:
                    return dist_a + dist_b + 1
                nb = node + stride
                mark = seen[nb]
                if mark == 0:
                    seen[nb] = 1
                    append(nb)
                elif mark == 2:
                    return dist_a + dist_b + 1
            front_a = nxt
            dist_a += 1
        else:
            nxt = []
            append = nxt.append
            for node in front_b:
                nb = node - 1
                mark = seen[nb]
                if mark == 0:
                    seen[nb] = 2
                    append(nb)
                elif mark == 1:
                    return dist_a + dist_b + 1
                nb = node + 1
                mark = seen[nb]
                if mark == 0:
                    seen[nb] = 2
                    append(nb)
                elif mark == 1:
                    return dist_a + dist_b + 1
                nb = node - stride
                mark = seen[nb]
                if mark == 0:
                    seen[nb] = 2
                    append(nb)
                elif mark == 1:
                    return dist_a + dist_b + 1
                nb = node + stride
                mark = seen[nb]
                if mark == 0:
                    seen[nb] = 2
                    append(nb)
                elif mark == 1:
                    return dist_a + dist_b + 1
            front_b = nxt
            dist_b += 1
    return -1


def _bitset_bfs(grid, stride, start, goal):
    """Bidirectional level BFS with frontiers as big integers.

    Cell i is bit i of the integer, so moving one cell sideways is a
    shift of 1 and one row is a shift of `stride`. The wall padding
    around the grid absorbs moves off the edge: they land on wall bits,
    which are never in the open mask.

    The two sides take turns expanding. Every expansion advances one
    side by one level and the searches meet when the level counts sum
    to the answer, so taking turns costs no more expansions than always
    expanding the narrower side -- and it avoids counting frontier bits
    on every level, which is itself a full pass over the integer.

    Meeting only has to be checked against the other frontier, not all
    cells it has reached: a generated cell reached earlier from the
    other end would already have been expanded from there, and that
    expansion would either have claimed the generating cell first or
    met this side then.

    Returns None when a frontier has stayed narrow for so many levels
    that the cell search will finish sooner; the caller then restarts
    with _cell_bfs. The wasted levels are bounded by the budget below.
    """
    cells = len(grid)
    # Reversed so cell 0 is the least significant bit.
    open_mask = int(grid.translate(_BIT_TABLE)[::-1], 2)
    bit_a = 1 << start
    bit_b = 1 << goal
    remaining = open_mask ^ bit_a ^ bit_b
    front_a = bit_a
    front_b = bit_b
    dist_a = 0
    dist_b = 0
    # A bitset level costs O(cells) C work however narrow the frontier
    # is. Past this many expansions a still-narrow frontier means a long
    # corridor, where per-cell work is cheaper; a wide frontier earns
    # another budget of levels instead.
    budget = cells // 256
    if budget < 192:
        budget = 192
    narrow = cells // 2000
    if narrow < 16:
        narrow = 16
    expansions = 0
    turn_a = True
    while front_a and front_b:
        if turn_a:
            spread = (
                (front_a << 1)
                | (front_a >> 1)
                | (front_a << stride)
                | (front_a >> stride)
            )
            if spread & front_b:
                return dist_a + dist_b + 1
            front_a = spread & remaining
            remaining ^= front_a
            dist_a += 1
        else:
            spread = (
                (front_b << 1)
                | (front_b >> 1)
                | (front_b << stride)
                | (front_b >> stride)
            )
            if spread & front_a:
                return dist_a + dist_b + 1
            front_b = spread & remaining
            remaining ^= front_b
            dist_b += 1
        turn_a = not turn_a
        expansions += 1
        if expansions & 63 == 0:
            # Checkpoint every 64 levels: counting bits is a full pass,
            # so it happens here and not on every level. A frontier of
            # a few cells after 64 levels on a large grid is a corridor,
            # not a growing diamond, and the cell search -- which only
            # pays for cells it touches -- will finish it sooner.
            size_a = front_a.bit_count()
            size_b = front_b.bit_count()
            smaller = size_a if size_a <= size_b else size_b
            if cells >= 30000 and smaller <= 8:
                return None
            if expansions >= budget:
                if smaller < narrow:
                    return None
                budget += budget // 2 + 64
    return -1


def _solve_maze(chunk):
    """Shortest S->E distance for one maze given as raw bytes.

    `chunk` holds the rows separated by LF with no trailing LF.
    """
    nl = chunk.find(b"\n")
    width = len(chunk) if nl < 0 else nl
    stride = width + 2
    # Pad with a wall border so neighbour offsets never wrap or leave the
    # grid: border row, then each row wrapped in '#', then a border row.
    # Replacing each LF with '##' closes one row and opens the next.
    border = b"#" * stride
    grid = border + b"#" + chunk.replace(b"\n", b"##") + b"#" + border

    row_len = width + 1  # row plus its LF in the original chunk
    s_pos = chunk.find(b"S")
    e_pos = chunk.find(b"E")
    start = (s_pos // row_len + 1) * stride + (s_pos % row_len) + 1
    goal = (e_pos // row_len + 1) * stride + (e_pos % row_len) + 1

    if len(grid) >= 6000:
        answer = _bitset_bfs(grid, stride, start, goal)
        if answer is not None:
            return answer
    return _cell_bfs(grid, stride, start, goal)


def solve(data):
    """Answer bytes for a whole input file holding one or more mazes."""
    answers = []
    for chunk in data.split(b"\n\n"):
        chunk = chunk.strip(b"\n")
        if chunk:
            answers.append(str(_solve_maze(chunk)))
    return ("\n".join(answers) + "\n").encode()


def main():
    os.umask(0o022)
    names = os.listdir("/input")
    name = names[0]
    with open(os.path.join("/input", name), "rb") as fh:
        data = fh.read()
    stem = name[:-3] if name.endswith(".in") else name
    os.makedirs("/output", exist_ok=True)
    with open(os.path.join("/output", stem + ".out"), "wb") as fh:
        fh.write(solve(data))


if __name__ == "__main__":
    main()
