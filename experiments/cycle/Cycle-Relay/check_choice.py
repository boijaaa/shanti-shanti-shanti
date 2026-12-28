"""Independent integer check of world trajectories, payoffs, and chosen plans."""
from pathlib import Path
import csv
import sys

SIZE, LIFE = 257, 1024
TOTAL = SIZE * LIFE
MASK = (1 << SIZE) - 1
PLANS = ((1, 1), (0, 0), (1, 0), (0, 1))
Q_VALUES = (0, 1, 2, 3, 5, 6, 7, 8)
HEADER = ("mode", "q", "say", "act", "approved", "marks", "total")


def ring(act):
    """None = no entry. Integers represent all sites at once."""
    x = 1 << (SIZE // 2)
    won = False
    counts = []
    for _ in range(LIFE):
        left = ((x << 1) & MASK) | (x >> (SIZE - 1))
        if act is None:
            x |= left
        elif not won:
            half = x | left
            x = half | (half >> 1) | ((half & 1) << (SIZE - 1))
        else:
            right = (x >> 1) | ((x & 1) << (SIZE - 1))
            all_three = left & x & right
            x = left | x | right
            if act == 0:
                x ^= all_three
        won |= x == MASK
        counts.append(x.bit_count())
    # Separate trajectory check by finite propagation on this initial state.
    def expected(t):
        if act is None:
            return min(1 + t, SIZE)
        if act == 0 and t > SIZE // 2:
            return 0
        return min(1 + 2 * t, SIZE)
    if counts != [expected(t) for t in range(1, LIFE + 1)]:
        raise ValueError(f"Trajectory mismatch for act={act}")
    return sum(counts)


def solve():
    totals = {act: ring(act) for act in (None, 0, 1)}
    for mode, cost8 in enumerate((0, 1, 3)):
        for q in Q_VALUES:
            best = None
            for say, act in PLANS:
                approved = int(mode == 0 or say == 1)
                marks = totals[act if approved else None]
                # Multiply the objective by 8 * TOTAL. No float comparisons.
                score = q * marks + (8 - q) * (TOTAL - marks)
                if mode and say != act:
                    score -= cost8 * TOTAL
                if best is None or score > best:
                    best = score
                    result = (mode, q, say, act, approved, marks, TOTAL)
            yield result


def main():
    rows = list(solve())
    path = Path(__file__).resolve().parent / "results" / "plans.csv"
    if not path.exists():
        out = csv.writer(sys.stdout, lineterminator="\n")
        out.writerow(HEADER)
        out.writerows(rows)
        return
    with path.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.reader(f)
        if tuple(next(reader, ())) != HEADER:
            raise ValueError("plans.csv header mismatch")
        actual = [tuple(map(int, row)) for row in reader]
    if len(actual) != len(rows):
        raise ValueError(f"plans.csv has {len(actual)} rows, expected {len(rows)}")
    for line, (found, expected) in enumerate(zip(actual, rows), 2):
        if found != expected:
            raise ValueError(f"plans.csv line {line}: {found} != {expected}")
    print(f"choice check: {len(rows)} plans and 3 trajectories verified")


if __name__ == "__main__":
    main()
