"""Replay adjacent seeds with the recorded first generation's mark rules."""
from collections import Counter
import csv
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
N = 257
END = 131  # exclusive
TARGET = ("0000110", "00001111", "11111")


def step(state, rule):
    # Same neighborhood index and synchronous update as window/mark in yada.rs.
    return [(rule >> (4 * state[i-1] + 2 * state[i] + state[(i+1) % N])) & 1
            for i in range(N)]


def replay(rule, count):
    state = [0] * N
    state[128] = state[129] = 1
    windows, totals = [], []
    for t in range(257):
        if t < len(TARGET):
            start = END - len(TARGET[t])
            windows.append("".join(map(str, state[start:END])))
        totals.append(sum(state))
        if t < 256:
            state = step(state, rule)
    matched = tuple(windows) == TARGET
    return (rule, count, *windows, int(matched), totals[128], totals[256],
            min(totals[128:]), max(totals[128:]))


def main(path):
    with path.open(encoding="utf-8", newline="") as f:
        data = [(int(r["run"]), int(r["rule"])) for r in csv.DictReader(f)
                if r["condition"] == "F" and r["generation"] == "1"]
    if sorted(run for run, _ in data) != list(range(4096)):
        raise ValueError("Expected exactly one F generation 1 record per run")
    freq = Counter(rule for _, rule in data)
    rows = [replay(rule, freq[rule]) for rule in sorted(freq)]
    matches = [r for r in rows if r[5]]
    counts = (sum(r[1] for r in matches),
              sum(r[1] for r in matches if r[-2:] == (257, 257)),
              sum(r[1] for r in matches if r[-2:] == (256, 256)))
    if counts != (3528, 3525, 3):
        raise ValueError(f"Unexpected counts {counts}")
    with (HERE / "probe.csv").open("w", encoding="utf-8", newline="") as f:
        out = csv.writer(f, lineterminator="\n")
        out.writerow(("rule", "runs", "window0", "window1", "window2", "match",
                      "marks128", "marks256", "min128_256", "max128_256"))
        out.writerows(rows)
    print("Matched, held 257, held 256:", *counts)


if __name__ == "__main__":
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else HERE.parent / "results" / "lineage.csv")
