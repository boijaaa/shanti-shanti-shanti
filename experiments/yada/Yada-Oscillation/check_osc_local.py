"""Exhaustive two-step gate audit. Python 3.10+, no third-party imports.

Usage: python -B check_osc_local.py [path/to/previous/results]
A masked neighbour is read as zero. The centre is always read.
B = both neighbours, C = centre only, L = left only, R = right only.
The OR target is a single simultaneous update, not an arbitrarily learned
rule applied without masks. The separate 'same_raw' test compares the latter.
"""
from collections import Counter
import csv
import itertools
from pathlib import Path
import sys

MODES = ("B", "LR", "RL", "BC", "CB", "LL", "RR")
MASKS = {"B": (1, 1), "C": (0, 0), "L": (1, 0), "R": (0, 1)}
PATTERNS = tuple(itertools.product([0, 1], repeat=5))
LABELS = "ABCDEF"


def update(rule, cells, mode):
    """The outermost two positions are dropped after each synchronous step."""
    left, right = MASKS[mode]
    return tuple(
        (rule >> (4 * a * left + 2 * b + c * right)) & 1
        for a, b, c in zip(cells, cells[1:], cells[2:])
    )


def audit(mode):
    correct, quiet, same_raw = set(), set(), set()
    target = tuple(int(any(x[1:4])) for x in PATTERNS)
    checked = 0
    for rule in range(256):
        actual, raw = [], []
        blank_stays_blank = True
        for x in PATTERNS:
            raw.append(update(rule, x, "B")[1])
            cells = x
            for step in mode:
                cells = update(rule, cells, step)
                if not any(x) and any(cells):
                    blank_stays_blank = False
            actual.append(cells[len(cells) // 2])
            checked += 1
        if tuple(actual) == target:
            correct.add(rule)
            if blank_stays_blank:
                quiet.add(rule)
        if actual == raw:
            same_raw.add(rule)
    if checked != 256 * 32:
        raise ValueError("Missing rule or window")
    return correct, quiet, same_raw


def records(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        for row in csv.DictReader(stream):
            if row["mode"] == "varied":
                yield row


def main():
    base = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent / "results"
    if len(sys.argv) == 1 and not (base / "frequencies.csv").exists():
        base = base.parent / "yada" / "results"
    counts = Counter()
    for row in records(base / "frequencies.csv"):
        counts[row["condition"], int(row["rule"])] += int(row["count"])
    # Require correct retention at every microstep, not just at the cycle end.
    retained, by_run = Counter(), Counter()
    for row in records(base / "runs.csv"):
        key = row["condition"], int(row["rule"])
        by_run[key] += 1
        if int(row["words_ok"]) == 240:
            retained[key] += 1
    if counts != by_run or any(sum(counts[c, r] for r in range(256)) != 4096 for c in LABELS):
        raise ValueError("Previous trial frequencies disagree")

    def weighted(data, ids):
        return [sum(data[c, r] for r in ids) for c in LABELS]

    expected = {"B": {254}, "LR": {94, 126, 222, 254}, "RL": {94, 126, 222, 254},
                "BC": {1, 254}, "CB": {254}, "LL": set(), "RR": set()}
    print("Totals below are ordered A, B, C, D, E, F (each out of 4096).")
    for mode in MODES:
        good, quiet, raw = audit(mode)
        if good != expected[mode] or quiet != good - {1}:
            raise ValueError((mode, good, quiet))
        print(mode, "OR", sorted(good), "blank-safe OR", sorted(quiet))
        print("  OR marks", weighted(counts, quiet),
              "OR + all 240 words", weighted(retained, quiet))
        print("  same_raw (not an accuracy criterion)", weighted(counts, raw))


if __name__ == "__main__":
    main()
