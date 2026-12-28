"""Independent list-based check of the 257-cell ring and the two release conditions.
Run: python independent.py. Python 3.10+, standard library only.
"""
from collections import Counter, defaultdict
import csv
from functools import lru_cache
from itertools import combinations
from pathlib import Path
from random import Random

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "inputs" if (ROOT / "inputs").is_dir() else ROOT / "Navras" / "inputs"
DOSES = dict(zip("ABCDEF", (0, 1, 2, 4, 8, 16)))


def learn(examples):
    positive, total = Counter(), Counter()
    for _, a, b in examples:
        before, after = (format(mask, "013b")[::-1] for mask in (a, b))
        padded = before[-1] + before + before[:1]
        for i, bit in enumerate(after):
            key = int(padded[i:i+3], 2)
            positive[key] += int(bit)
            total[key] += 1
    return sum(2 ** k for k in total if 2 * positive[k] > total[k])


@lru_cache(None)
def connectivity(index):
    gen = Random(20261228 + index)
    votes = [[] for _ in range(8)]
    for a,b in combinations(range(8), 2):
        invert = gen.choice((-1,1)) < 0
        votes[a].append((b, invert))
        votes[b].append((a, invert))
    return votes


@lru_cache(None)
def next_internal(index, h):
    bits = [int(b) for b in format(h, "08b")[::-1]]
    for i, votes in enumerate(connectivity(index)):
        bits[i] = int(sum(bits[j] ^ inverse for j, inverse in votes) >= 4)
    return sum(bit << i for i, bit in enumerate(bits))


@lru_cache(None)
def history(index, initial):
    states = [initial]
    for _ in range(29):
        updated = next_internal(index, states[-1])
        if updated == states[-1]:
            return tuple(states)
        assert updated not in states
        states.append(updated)
    raise AssertionError("No internal fixed point")


@lru_cache(None)
def observe(rule, pulses):
    # As soon as h settles, there can be no more triggers. The time index
    # records the observer's reference only and is not an input to either map.
    table = [int(bit) for bit in format(rule, "08b")[::-1]]
    ring = [0] * 257
    onset, sustained = 0, True
    for t in range(1, 513):
        border = ring[-1:] + ring + ring[:1]
        ring = [table[4*a + 2*b + c] for a, b, c in zip(border, border[1:], border[2:])]
        if t in pulses:
            ring[128] = 1
        if not onset and any(ring):
            onset = t
        if t >= 257 and not all(ring):
            sustained = False
    return onset, sustained


def run_checks():
    training = defaultdict(list)
    with (DATA / "training.csv").open(encoding="utf-8", newline="") as fp:
        lines = csv.reader(fp)
        next(lines)
        for row in lines:
            run, example, word, old, new = map(int,row)
            assert example == len(training[run])+1
            training[run].append((word, old, new))
    assert set(training) == set(range(4096))
    assert all(len(samples) == 16 for samples in training.values())
    with (DATA / "runs.csv").open(encoding="utf-8", newline="") as fp:
        old_rules = {(int(r["run"]),r["condition"]):int(r["rule"]) for r in csv.DictReader(fp)}
    assert len(old_rules) == 24576
    print("condition,settled_n,settled_started,unsettled_test_n,first_at_1,zero_t1,first_after_1,late_full_257_512,already_fixed,latest_t,latest_runs")
    for label, n in DOSES.items():
        c = Counter()
        starts = defaultdict(list)
        for run, examples in training.items():
            rule = learn(examples[:n])
            assert rule == old_rules[run, label] and rule % 2 == 0
            idx = run % 128
            middle = examples[n//2-1][0] if n//2 else 0
            final = examples[n-1][0] if n else 0
            h0 = history(idx, middle)[-1] ^ final
            seq = history(idx, h0)
            # The settled version starts at the final internal state.
            assert next_internal(idx,seq[-1]) == seq[-1]
            assert observe(rule, ()) == (0,False)
            c['settled_n'] += 1
            c['already_fixed'] += len(seq)==1
            pulses = tuple(i for i,(a,b) in enumerate(zip(seq,seq[1:]),1) if (a % 2) != (b % 2))
            t, sustained = observe(rule, pulses)
            assert t == (pulses[0] if pulses else 0)
            if t:
                starts[t].append(run)
            if t == 1:
                c["early"] += 1
            if t > 1:
                c["late"] += 1
                c["late_full"] += sustained
        latest = max(starts, default=0)
        print(label,c['settled_n'],0,len(training),c["early"],len(training)-c["early"],c["late"],
              c["late_full"],c["already_fixed"],latest," ".join(map(str, sorted(starts[latest]))),sep=",")
    print("All 24576 fitted rules and fully settled cases verified.")


if __name__ == "__main__":
    run_checks()
