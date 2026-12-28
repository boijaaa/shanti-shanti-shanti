"""Independent GAM check. Uses Python 3.10+ and the standard library only.

Usage: python -B check_gam.py
Optional: python -B check_gam.py INPUT_DIRECTORY [SUMMARY_CSV]
"""
import cmath
import csv
import math
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CLOCKS = ("external", "start", "dense", "flat")
DOSES = dict(zip("ABCDEF", (0, 1, 2, 4, 8, 16)))
TESTS = ("shift", "swap")
N = 256 * 32 * 2


def require(ok, detail):
    if not ok:
        raise ValueError(detail)


def rows(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        yield from csv.DictReader(f)


def generate():
    x = 1.0
    for n in range(128):
        nxt = 1.0 + 1.0 / x
        if x == nxt:
            return x, n
        x = nxt
    raise ValueError("The iteration did not reach a floating-point fixed point.")


def table(phi, flat):
    entries = []
    for elapsed in range(512 + 48):
        z = tuple(cmath.exp(1j * math.tau * (elapsed * rate / 32 + j / phi))
                  for j, rate in enumerate((1, phi, phi * phi)))
        weight = 1.0 if flat else 1.0 + 0.8 * sum(a.real for a in z) / 3
        entries.append((weight, *(weight * a for a in z)))
    return entries


def feature(seq, start, clock, waves):
    # Determine the first observed event independently for either orientation.
    if clock == "external":
        lag = start
    elif clock == "start":
        lag = 0
    else:
        lag = -min(seq)
    total = 0.0
    a = b = c = 0j
    for position in seq:
        w, x, y, z = waves[position + lag]
        total += w
        a += x
        b += y
        c += z
    product = (a / total) * (b / total) * (c / total).conjugate()
    return product / max(abs(product), 1e-12)


def score_one(seq, start, clock, waves):
    return (feature(seq, start, clock, waves),
            feature([47 - x for x in seq], start, clock, waves))


def inputs(directory):
    swaps = {}
    for r in rows(directory / "perturbation.csv"):
        k = int(r["id"]), int(r["example"])
        require(k not in swaps, ("duplicate", k))
        swaps[k] = int(r["remove"]), int(r["insert"])
    require(len(swaps) == 256 * 32, "Expected 8,192 perturbations.")
    ids = set()
    for r in rows(directory / "patterns.csv"):
        i = int(r["id"])
        require(i not in ids, ("duplicate pattern", i))
        ids.add(i)
        seq, train, test = [list(map(int, r[k].split()))
                            for k in ("dense_positions", "train_starts", "test_starts")]
        require(len(set(seq)) == len(seq) == 12 and 0 <= min(seq) <= max(seq) < 48, i)
        require(len(set(train)) == len(train) == 16 and 0 <= min(train) <= max(train) < 256, i)
        require(len(set(test)) == len(test) == 32 and 256 <= min(test) <= max(test) < 512, i)
        cases = []
        for j, offset in enumerate(test):
            src, dst = swaps[i, j]
            require(src in seq and dst not in seq and 0 <= dst < 48, (i, j))
            cases.append(("shift", offset, seq))
            cases.append(("swap", offset, [dst if n == src else n for n in seq]))
        yield seq, train, cases
    require(ids == set(range(256)), "Incomplete pattern IDs.")


def recompute(directory):
    phi, steps = generate()
    print(f"GAM check: fixed point {phi!r}, {steps} updates.")
    data = list(inputs(directory))
    points2 = Counter()
    for clock in CLOCKS:
        waves = table(phi, clock == "flat")
        for seq, train, cases in data:
            templates = [score_one(seq, s, clock, waves) for s in train]
            test = [(kind, score_one(pos, s, clock, waves)) for kind, s, pos in cases]
            for label, k in DOSES.items():
                centers = [sum(pair[b] for pair in templates[:k]) / max(k, 1)
                           for b in range(2)]
                for kind, pair in test:
                    for b, f in enumerate(pair):
                        gap = abs(f - centers[1 - b])**2 - abs(f - centers[b])**2
                        # Twice the earned points, so ties are counted exactly.
                        points2[clock, label, kind] += 1 if abs(gap) <= 1e-10 else 2 * int(gap > 0)
    return {k: v / (2 * N) for k, v in points2.items()}


def verify(results, summary):
    seen = set()
    for r in rows(summary):
        key = r["clock"], r["condition"], r["test"]
        if key[0] not in CLOCKS:
            continue
        require(key in results and key not in seen, ("unexpected or duplicate", key))
        seen.add(key)
        reported = float(r["accuracy"])
        # Accuracy can be serialized as a rounded decimal. Require the same
        # half-point numerator and agreement to at least eight decimal places.
        numerator = round(reported * 2 * N)
        require(numerator == results[key] * 2 * N and abs(reported - results[key]) <= 5.1e-9,
                (key, results[key], reported))
    require(seen == set(results), ("missing", sorted(set(results) - seen)))
    print(f"{len(seen)} GAM rows verified ({len(seen) * N:,} decisions).")


if __name__ == "__main__":
    directory = Path(sys.argv[1]) if len(sys.argv) >= 2 else ROOT / "inputs"
    summary = Path(sys.argv[2]) if len(sys.argv) >= 3 else ROOT / "results" / "gam.csv"
    values = recompute(directory)
    for clock in CLOCKS:
        for kind in TESTS:
            print(clock, kind, *[values[clock, label, kind] for label in DOSES])
    if summary.is_file():
        verify(values, summary)
    else:
        print(f"Recomputed scores only. No summary at {summary}.")
