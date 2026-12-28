"""Independently verify phase carry-over and downstream routes with Python integers.

Usage: python -B check_yada.py [path/to/routes.csv]
Python 3.10+; standard library only. Bit i corresponds to site i.
"""
import csv
import math
import sys
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parent
N = 257
STEPS = 1024
SEEDS = ((128,), (32,), (224,), (61, 195), (0, 70, 201))
SIZE = N * len(SEEDS)
ALL = (1 << SIZE) - 1
FIRST = (1 << N) - 1
OTHER = FIRST ^ ALL
# Each lane holds a separate arrangement. Mask off cross-lane shifts, then
# reinsert the opposite endpoint in the same lane for a ring.
LOW = sum(1 << (N * j) for j in range(len(SEEDS)))
HIGH = LOW << (N - 1)
INIT = sum(1 << (N * j + x) for j, positions in enumerate(SEEDS) for x in positions)
FIELDS = ("first", "full257", "full513", "layouts", "n32", "n256", "n1024")


def require(condition, detail):
    if not condition:
        raise ValueError(detail)


def load(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        yield from csv.DictReader(stream)


def expected_offsets():
    offsets = {48}
    changes = {(int(r["id"]), int(r["example"])): (int(r["remove"]), int(r["insert"]))
               for r in load(ROOT / "inputs" / "perturbation.csv")}
    require(len(changes) == 8192, "Incomplete swaps")
    for row in load(ROOT / "inputs" / "patterns.csv"):
        seq = set(map(int, row["dense_positions"].split()))
        for j, start in enumerate(map(int, row["test_starts"].split())):
            old, new = changes[int(row["id"]), j]
            offsets.add(start + 48)
            for pat in [seq, (seq - {old}) | {new}]:
                offsets.add(48 - min(pat))
                offsets.add(48 - (47 - max(pat)))
    return offsets


def fixed_point():
    x = 1.0
    for _ in range(128):
        y = 1.0 + 1.0 / x
        if y == x:
            return y
        x = y
    raise ValueError("No floating-point fixed point")


P = fixed_point()


@lru_cache(None)
def read_left(t):
    v = sum(math.cos(math.tau * (t * f / 32.0 + j / P))
            for j, f in enumerate((1.0, P, P * P)))
    require(abs(v) > 1e-11, f"Sign near numerical roundoff at {t}")
    return v >= 0.0


@lru_cache(None)
def schedule(offset):
    # At step one, the input's 48 observed positions have already elapsed.
    return bytes(read_left(t) for t in range(offset, offset + STEPS))


def one_side(rule, neighbor):
    # At a site, just three entries of the original truth table can light
    # the site. The all-zero input is required to remain blank.
    return (bool(rule & (1 << neighbor)), bool(rule & 4),
            bool(rule & (1 << (neighbor + 2))))


def evaluate(world, offset, rule):
    require(world in {"ring", "line"} and offset >= 0 and 0 <= rule < 256 and not rule & 1,
            (world, offset, rule))
    ring = world == "ring"
    side = (one_side(rule, 1), one_side(rule, 4))
    x = INIT
    first = n32 = n256 = 0
    ok257 = ok513 = other513 = True
    for t, left in enumerate(schedule(offset), 1):
        if left:
            adjacent = (x << 1) & (ALL ^ LOW)
            if ring:
                adjacent |= (x & HIGH) >> (N - 1)
        else:
            adjacent = (x >> 1) & (ALL ^ HIGH)
            if ring:
                adjacent |= (x & LOW) << (N - 1)
        only_side, only_self, both = side[left]
        nxt = adjacent & ~x if only_side else 0
        if only_self:
            nxt |= x & ~adjacent
        if both:
            nxt |= x & adjacent
        x = nxt
        n = (x & FIRST).bit_count()
        if n == N and not first:
            first = t
        if t == 32:
            n32 = n
        if t == 256:
            n256 = n
        if t >= 257 and n != N:
            ok257 = False
        if t >= 513:
            ok513 &= n == N
            other513 &= (x & OTHER) == OTHER
    return first, int(ok257), int(ok513), int(other513), n32, n256, n


def verify(path):
    observed, offsets, rules = set(), set(), set()
    for i, row in enumerate(load(path), 2):
        key = row["world"], int(row["offset"]), int(row["rule"])
        require(key not in observed, ("duplicate route", i, key))
        observed.add(key)
        offsets.add(key[1])
        rules.add(key[2])
        actual = tuple(int(row[k]) for k in FIELDS)
        expected = evaluate(*key)
        require(expected == actual, (i, key, FIELDS, expected, actual))
    required = expected_offsets()
    require(not (required - offsets), ("missing input phases", required - offsets))
    require(len(rules) == 11, ("expected eleven observed rules", sorted(rules)))
    require(len(observed) == len(offsets) * len(rules) * 2, "Missing route keys")
    print(f"Verified {len(observed):,} routes, {len(offsets)} offsets, "
          f"{len(rules)} rules, 2 worlds, 5 layouts, 7 fields.")


if __name__ == "__main__":
    file = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "results" / "routes.csv"
    if file.is_file():
        verify(file)
    else:
        print(f"{len(expected_offsets())} observed input offsets, waiting for {file.name}.")
        for w in ("ring", "line"):
            print(w, "offset=48, rule=254", evaluate(w, 48, 254))
