"""Independently audit every selected policy using 257-bit sets. Python 3.10+.

Run from any directory with "python -B check.py". A positional CSV path
may be supplied to audit a different export with the same columns.
"""
import csv
import sys
from functools import lru_cache
from pathlib import Path

N = 257
MASK = (1 << N) - 1
END = 1024
KEYS = ("rule", "world", "policy")
FIELDS = ("sum512", "peak512", "early", "late", "nearly", "nlate", "full")


def require(test, message):
    if not test:
        raise ValueError(message)


@lru_cache(maxsize=131072)
def update(rule, ring, action, cells):
    """Bit i represents position i, with the left neighbour at i-1."""
    left = right = 0
    if action & 1:
        left = (cells << 1) & MASK
        if ring:
            left |= cells >> (N - 1)
    if action & 2:
        right = cells >> 1
        if ring:
            right |= (cells & 1) << (N - 1)
    # Partition all 257 positions by their (left, centre, right) input.
    # The eight sets are disjoint. Their indices are the input values 0..7.
    lo = MASK ^ left
    c0 = MASK ^ cells
    r0 = MASK ^ right
    groups = (lo & c0 & r0, lo & c0 & right, lo & cells & r0, lo & cells & right,
              left & c0 & r0, left & c0 & right, left & cells & r0, left & cells & right)
    result = 0
    while rule:
        bit = rule & -rule
        result |= groups[bit.bit_length() - 1]
        rule -= bit
    return result, result.bit_count()


def period(values):
    """Smallest exact period within the window. A constant is coded as 0."""
    for p in range(1, min(16, len(values) // 6) + 1):
        if values[p:] == values[:-p]:
            return 0 if p == 1 else p
    return 0


def trajectory(rule, world, policy):
    require(world in ("ring", "line"), f"unknown world {world!r}")
    require(0 <= rule <= 255 and rule & 1 == 0, f"invalid or nonquiet rule {rule}")
    require(len(policy) == 13 and set(policy) <= set("0123"), f"invalid policy {policy!r}")
    ring = world == "ring"
    response = tuple(map(int, policy))
    for a in range(4):
        require(update(rule, ring, a, 0) == (0, 0), "activity from blank input")
    cells, count, a = 1 << (N // 2), 1, response[0]
    actions, counts = [], []
    visited = {}
    while len(actions) < END:
        # This pair fixes all future states. Repeat only a proven exact
        # state cycle, never extrapolate from the count alone.
        key = (cells, a)
        if key in visited:
            start = visited[key]
            extra = END - len(actions)
            copies = 1 + (extra - 1) // (len(actions) - start)
            actions.extend((actions[start:] * copies)[:extra])
            counts.extend((counts[start:] * copies)[:extra])
            break
        visited[key] = len(actions)
        cells, new_count = update(rule, ring, a, cells)
        actions.append(a)
        counts.append(new_count)
        diff = (new_count > count) - (new_count < count)
        a = response[2 + 3 * a + diff]
        count = new_count
    # Index 0 is the first update, not the initial seed.
    return (sum(counts[:512]), max(1, max(counts[:512])),
            period(actions[32:128]), period(actions[768:1024]),
            period(counts[32:128]), period(counts[768:1024]),
            int(min(counts[256:1024]) == N))


def verify(path):
    # Group first so that every row, including repeated policy selections,
    # must agree on the scores and only unique trajectories need simulation.
    unique = {}
    total = 0
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        missing = set(KEYS + FIELDS) - set(reader.fieldnames or ())
        require(not missing, f"missing columns {sorted(missing)}")
        for row in reader:
            total += 1
            key = int(row["rule"]), row["world"], row["policy"]
            actual = tuple(int(row[name]) for name in FIELDS)
            previous, n = unique.setdefault(key, (actual, reader.line_num))
            if previous != actual:
                raise ValueError(f"rows {n} and {reader.line_num} disagree for {key}")
    require(total > 0, "empty selection")
    for key in sorted(unique):
        reported, line = unique[key]
        expected = trajectory(*key)
        if expected != reported:
            diff = {f: (x, y) for f, x, y in zip(FIELDS, reported, expected) if x != y}
            raise ValueError(f"row {line}, {key}, (file, computed) {diff}")
    print(f"{path.name}: {total:,} rows, {len(unique):,} distinct trajectories, "
          f"all {len(FIELDS)} fields verified. Blank input stays blank.")


if __name__ == "__main__":
    verify(Path(sys.argv[1]) if len(sys.argv) > 1 else
           Path(__file__).resolve().parent / "results" / "selected.csv")
