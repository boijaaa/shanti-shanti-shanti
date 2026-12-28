"""Audit the main relay tree using Python standard library only.

Run python -B verify_tree.py in the experiment directory after regenerating results.
This rebuilds teacher labels from its fitted behavior. It checks the support of
the local rule, all training symbols, constant-first ties and full-domain tests.
It does not assume the Rust RNG's order among equally good nonconstant literals.
"""
import csv
from pathlib import Path
from collections import Counter
from functools import lru_cache

DOSES = dict(zip("ABCDEF", (0, 1, 2, 4, 8, 16)))
BITS = tuple(1 << i for i in range(256))
ALL = (1 << 256) - 1
COLUMNS = tuple(sum(BITS[w] for w in range(256) if (w >> i) & 1) for i in range(8))
# A feature is its complete truth table on 256 different symbols. Training
# subsets and disjointness between consecutive generations become bit masks.
FEATURES = (0, ALL) + tuple(a for col in COLUMNS for a in (col, ALL ^ col))
IDEAL = sum(1 << i for i in range(8) if i != 0)
ORACLE = (IDEAL, COLUMNS, 0)
RUNS = 4096
TREE = 31


@lru_cache(maxsize=8192)
def support(mask):
    assert mask < 8192 and 1 <= mask.bit_count() <= 5, mask
    seen = 0
    # Cyclic triples, beginning with site i as the left input.
    ring = [int(c) for c in format(mask, "013b")[::-1]]
    padded = ring + ring[:2]
    for i in range(13):
        triple = 4 * padded[i] + 2 * padded[i+1] + padded[i+2]
        seen |= 1 << triple
    return seen


@lru_cache(maxsize=65536)
def word_map(feats):
    assert len(feats) == 16, feats
    return tuple(FEATURES[f] for f in bytes.fromhex(feats))


def check_node(parent, rule, feats, inputs, k):
    teacher, labels, reserved = parent
    raw = bytes.fromhex(inputs)
    assert len(raw) == k * 3
    seen = used = 0
    for j in range(0, len(raw), 3):
        used |= BITS[raw[j]]
        seen |= support(raw[j+1] * 256 + raw[j+2])
    assert used.bit_count() == k and not (used & reserved), 'Repeated or reused question'
    # A deterministic teacher gives identical labels for all appearances of a
    # triple. Missing triples are assigned zero. No rule copying is necessary.
    assert rule == teacher & seen, (teacher, rule, seen)
    y = word_map(feats)
    for target, output in zip(labels, y):
        expected = target & used
        assert expected == output & used, 'Wrong predicted training symbol'
        if not expected:
            assert output == 0, 'Empty/all-zero column must select zero'
        elif expected == used:
            assert output == ALL, 'All-one column must select one'
    return rule, y, used


def tally(models, totals):
    chain = [False] * (TREE + 1)
    for node in range(1, TREE + 1):
        rule, mapping, _ = models[node]
        exact = (rule == IDEAL and mapping == COLUMNS)
        chain[node] = exact and (node == 1 or chain[node // 2])
    for generation in range(5):
        first = 1 << generation
        totals['left' + str(generation)] += chain[first]
        totals['any' + str(generation)] += any(chain[first:2*first])
        totals['all' + str(generation)] += all(chain[first:2*first])
        totals['nodes' + str(generation)] += sum(chain[first:2*first])
        if generation:
            totals['both' + str(generation)] += chain[first] and chain[first+1]
    totals['trees'] += 1


def score_bits(models):
    """Independently reconstruct the five archived per-tree bit masks."""
    complete = spread = identity = equal = single = 0
    for i in range(1, TREE + 1):
        rule, columns, _ = models[i]
        bit = 1 << (i-1)
        if rule == IDEAL:
            spread |= bit
        if columns == COLUMNS:
            identity |= bit
        if (rule, columns) == models[1][:2]:
            equal |= bit
        # A single seed on a ring needs 001,010,100,011,110 and 111,
        # and silence on 000. Pattern 101 never occurs before saturation.
        if rule & 1 == 0 and (rule | (1 << 5)) == IDEAL:
            single |= bit
    complete = spread & identity
    return complete, spread, identity, equal, single


def audit(filename=Path("results/models.csv")):
    if not __debug__:
        raise RuntimeError("Run Python without -O for integrity checks")
    out = {c: Counter() for c in DOSES}
    masks = {}
    archived = filename.with_name('trees.csv')
    if archived.exists():
        with archived.open(encoding='utf-8', newline='') as f:
            reader = csv.reader(f)
            next(reader)
            for arm, c, r, *values in reader:
                if arm == 'varied':
                    assert (c, int(r)) not in masks
                    masks[c, int(r)] = tuple(int(x, 16) for x in values)
        assert len(masks) == RUNS * len(DOSES)
    finished = set()
    pending = {}
    with filename.open(encoding="utf-8", newline="") as f:
        reader = csv.reader(f)
        header = next(reader)
        assert header == 'condition,run,node,rule,features,inputs'.split(','), header
        for c, run, number, rule, feats, inputs in reader:
            key = c, int(run)
            n = int(number)
            assert 0 <= key[1] < RUNS and 1 <= n <= TREE and key not in finished
            models = pending.get(key)
            if models is None:
                models = pending[key] = [ORACLE] + [None] * TREE
            assert models[n] is None and models[n // 2] is not None
            try:
                models[n] = check_node(models[n // 2], int(rule), feats, inputs, DOSES[c])
            except AssertionError as e:
                raise AssertionError((key, n, e.args)) from e
            if n == TREE:
                assert all(m is not None for m in models)
                if masks:
                    assert score_bits(models) == masks[key], key
                tally(models, out[c])
                finished.add(key)
                del pending[key]
    assert not pending and len(finished) == RUNS * len(DOSES)
    assert all(t["trees"] == RUNS for t in out.values())
    return out


if __name__ == "__main__":
    data = audit()
    print(f"PASS {len(data)*RUNS*TREE:,} main models, {len(data)*RUNS:,} complete trees.")
    print("left = fixed left branch, any = any branch, all = all branches,")
    print("both = both children of the fixed parent. Each requires all ancestors to pass.")
    print("nodes = count of passing nodes with passing ancestry, not separate trials.")
    keys = ["trees"] + [k + str(g) for k in ["left","any","all","both","nodes"]
                        for g in range(int(k=="both"), 5)]
    print("condition," + ",".join(keys))
    for c, counts in data.items():
        print(c + "," + ",".join(str(counts[k]) for k in keys))
