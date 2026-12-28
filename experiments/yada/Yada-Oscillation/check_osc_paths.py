"""Check the 257-site paths and all F summaries with circular bit sets. Python 3.10+."""
from collections import Counter
import csv
from functools import cache
from pathlib import Path

if not __debug__:
    raise SystemExit("Run without -O to enable assertions.")
ROOT = Path(__file__).resolve().parent / "results"
N = 257
SEED = 1 << 128
plans = dict(baseline=["Base"]*256, cut8=["LR"]*8+["Base"]*248,
             internal=["LR"]*256, reverse=["RL"]*256, pulse=["Pulse"]*256,
             fixed=["Left"]*256, parallel=["Split"]*256, cut128=["LR"]*128+["Base"]*128)


def rows(name):
    with (ROOT / (name + ".csv")).open(encoding="utf8", newline="") as f:
        yield from csv.DictReader(f)


def cycle(rule, gate, x, n=N):
    mask = (1 << n) - 1

    def step(y, visible):
        a = ((y << 1) & mask | y >> (n-1)) if "L" in visible else 0
        c = (y >> 1 | (y & 1) << (n-1)) if "R" in visible else 0
        groups = [mask]
        for v in (a, y, c):
            groups = [b for g in groups for b in (g & ~v, g & v)]
        return sum(g for i, g in enumerate(groups) if rule & (1 << i))

    mid = step(x, "LR" if gate in ("Base", "Pulse") else "R" if gate == "RL" else "L")
    if gate == "Base":
        return mid, mid
    if gate == "Split":
        return mid, mid | step(x, "R")
    return mid, step(mid, {"LR":"R", "RL":"L", "Left":"L", "Pulse":""}[gate])


def exact(r, gate):
    return all((cycle(r, gate, x, 5)[1] & 4 > 0) == bool(x & 14) for x in range(32))


def check_paths():
    rules = {int(r["rule"]) for r in rows("frequencies") if r["mode"] == "varied"}
    plans["scramble"] = [r["gate"] for r in rows("osc_traces")
                         if r["arm"] == "scramble" and r["cycle"] != "0"][:256]
    assert len(plans["scramble"]) == 256 and set(plans["scramble"]) == {"LR", "RL"}
    paths = {}
    stream = iter(rows("osc_traces"))
    for start in stream:
        r, arm = int(start["rule"]), start["arm"]
        assert list(start.values())[2:] == ["0", "Start", "1", "1", "2", "0"]
        gates = set(plans[arm])
        assert all(cycle(r, g, 0) == (0, 0) for g in gates)
        x, pair, counts, mixed = SEED, (SEED >> 1) | (SEED << 1), [1], True
        for t, gate in enumerate(plans[arm], 1):
            mid, x = cycle(r, gate, x)
            _, pair = cycle(r, gate, pair)
            half = min(t+1, 128)
            mixed &= pair == ((1 << (2*half+1))-1) << (128-half)
            counts.append(x.bit_count())
            moment = sum(i-128 for i in range(N) if mid >> i & 1)
            actual = [r, arm, t, gate, mid.bit_count(), counts[-1], pair.bit_count(), moment]
            assert list(next(stream).values()) == list(map(str, actual)), actual
        assert (r, arm) not in paths
        paths[r, arm] = (counts == [min(N, 1+2*t) for t in range(257)],
                         min(counts[128:]) == N, all(exact(r,g) for g in gates), mixed,
                         counts[128], counts[129], counts[256], 0 in counts)
    assert set(paths) == {(r, a) for r in rules for a in plans}
    print("osc_traces.csv", len(paths)*257, "rows verified")
    return paths


def check_breath(rules):
    results = {}
    stream = iter(rows("osc_breath"))
    for start in stream:
        r, mode, k = int(start["rule"]), start["mode"], int(start["growth_steps"])
        assert list(start.values())[3:] == ["0", "start", "1"]
        x, ns = SEED, [1]
        for t in range(1, 769):
            if t % (k+1):
                act = "grow"
                x = cycle(r, "Base" if mode == "raw" else "LR", x)[1]
            else:
                act = "erode"
                x &= ((x << 1) | (x >> 256)) & ((x >> 1) | (x << 256))
            ns.append(x.bit_count())
            actual = [r, mode, k, t, act, ns[-1]]
            assert list(next(stream).values()) == list(map(str, actual)), actual
        late = min(ns[385:]) == N
        rhythm = all(ns[j-1] > max(ns[j-k-1], ns[j]) for j in range(k+1, 16*(k+1)+1, k+1))
        assert (r, mode, k) not in results
        results[r, mode, k] = late, rhythm, late and rhythm, ns[-1]
    assert set(results) == {(r, m, k) for r in rules for m in ("raw","masked") for k in (1,2,3)}
    print("osc_breath.csv", len(results)*769, "rows verified")
    return results


@cache
def step13(r, gate, x):
    return cycle(r, gate, x, 13)[1]


@cache
def panel(r, arm, x):
    late = True
    for t, g in enumerate(plans[arm], 1):
        x = step13(r, g, x)
        if not x:
            return False, True
        if t >= 128 and x != 8191:
            late = False
    return late, False


def check_f(paths, breath):
    masks = {r["run"]:int(r["new_mask"]) for r in rows("training") if r["example"] == "16"}
    series = Counter((int(r["rule"]), r["words_ok"] == "240", masks[r["run"]])
                     for r in rows("runs") if r["condition"] == "F" and r["mode"] == "varied")
    assert sum(series.values()) == len(masks) == 4096
    arms = set()
    for row in rows("osc_summary"):
        if row["condition"] != "F":
            continue
        arm = row["arm"]
        arms.add(arm)
        total = [0]*15
        for (r, ok, x), n in series.items():
            strict, late, tr, mixed, *rest = paths[r, arm]
            base, _, raw, *_ = paths[r, "baseline"]
            full, dead = panel(r, arm, x)
            eligible = 0 < x < 8191
            v = [strict, late, tr and ok, mixed and ok, *rest, eligible, eligible and full, dead,
                 strict and not base, base and not strict, ok and tr and not raw, ok and raw and not tr]
            total = [a+n*b for a,b in zip(total, v)]
        assert list(map(int, list(row.values())[3:])) == [4096]+total, (arm, total)
    assert arms == set(plans)
    found = set()
    for row in rows("osc_breath_summary"):
        if row["condition"] == "F":
            m, k = row["mode"], int(row["growth_steps"])
            found.add((m,k))
            total = [sum(n*breath[r,m,k][i] for (r, _, _),n in series.items()) for i in range(4)]
            assert list(map(int, list(row.values())[4:])) == total
    assert len(found) == 6
    print("F verified for all nine arms and all six growth/erosion conditions.")


if __name__ == "__main__":
    paths = check_paths()
    check_f(paths, check_breath({r for r, _ in paths}))
