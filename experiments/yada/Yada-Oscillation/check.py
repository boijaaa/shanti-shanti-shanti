"""Independent trajectory audit for yada.rs. Python 3.10+, standard library."""
import csv
from pathlib import Path

N = 257
STEPS = 256
CENTER = N // 2
MASK = (1 << N) - 1
TARGET = tuple(min(N, 1 + 2 * t) for t in range(STEPS + 1))


def require(test, message):
    if not test:
        raise ValueError(message)


def evolve(rule, word):
    """Bit j is site j. Rotate to align every site's two neighbours."""
    left = ((word << 1) & MASK) | (word >> (N - 1))
    right = (word >> 1) | ((word & 1) << (N - 1))
    # Split the sites into disjoint sets in order 000, 001, ..., 111.
    parts = [MASK]
    for field in (left, word, right):
        parts = [subset & state for subset in parts for state in (MASK ^ field, field)]
    return sum(subset for k, subset in enumerate(parts) if rule & (1 << k))


def trajectory(rule, word):
    yield word
    for _ in range(STEPS):
        word = evolve(rule, word)
        yield word


def analyze():
    counts = {}
    perfect = []
    seed = 1 << CENTER
    for rule in range(256):
        for flag in (0, 1):
            counts[rule, flag] = tuple(w.bit_count() for w in trajectory(rule, seed * flag))
        if not any(counts[rule, 0]) and counts[rule, 1] == TARGET:
            perfect.append(rule)

    # Blank forces bit 0 off. Reaching width 3, then 5 forces six bits on.
    required = sum(1 << i for i in (1, 2, 4, 3, 6, 7))
    require(perfect == [required, required | (1 << 5)], f"Single seed: {perfect}")
    print(f"Single seed, exact growth and blank stays blank: {perfect}")

    # Verify positions as well as counts for the two candidate rules.
    pair = (seed << 1) | (seed >> 1)
    for rule in perfect:
        single = list(trajectory(rule, seed))
        double = list(trajectory(rule, pair))
        for t in range(STEPS + 1):
            width = min(N, 2 * t + 1)
            require(single[t] == ((1 << width) - 1) << ((N - width) // 2),
                    f"Single seed shape: {rule=}, {t=}")
            outer = min(N, 2 * t + 3)
            block = ((1 << outer) - 1) << ((N - outer) // 2)
            # At t=0 both starts have a gap; rule 222 never fills it.
            expected = block ^ seed if t == 0 or rule == required else block
            require(double[t] == expected, f"Two-seed shape: {rule=}, {t=}")
        print(f"Two seeds at {CENTER-1} and {CENTER+1}, rule {rule}: "
              f"counts t=0,1,127,256 = {[double[t].bit_count() for t in (0,1,127,256)]}")
    return counts


def verify(path, counts):
    """Allow either row order, but reject duplicates, omissions and extra records."""
    length = STEPS + 1
    seen = bytearray(256 * 2 * length)
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.reader(stream)
        require(next(reader, None) == ["rule", "seed", "t", "count"], "Unexpected CSV header")
        for row in reader:
            rule, seed, t, reported = map(int, row)
            require((rule, seed) in counts and 0 <= t <= STEPS, f"Invalid key: {row}")
            slot = (2 * rule + seed) * length + t
            require(not seen[slot], f"Duplicate row: {row}")
            seen[slot] = 1
            expected = counts[rule, seed][t]
            require(reported == expected, f"Line {reader.line_num}: {row} expected {expected}")
    require(all(seen), f"Missing {seen.count(0)} rows")
    print(f"rules.csv: all {len(seen):,} records verified, no missing or duplicate keys.")


if __name__ == "__main__":
    verify(Path(__file__).resolve().parent / "results" / "rules.csv", analyze())
