"""Recheck the finite NL-SIE circuit analysis (Python 3.10+, standard library).

Run with python verify_circuit_choices.py. No network, model calls, or data files.
Grammar: boijaaa/nonlinear-structural-intervention-engine, commit
6c6c80f753b67df2124281557fbb9b433e95c648, nlsie/structural_memory.py
and experiments/functional_compression/{check,codec,minimum}.py.

The post-gate interventions below are an additional audit condition. The
repository benchmark itself flips an input bit. We count ordered circuits,
one occurrence of each legal parameter tuple, and all 16 inputs per tuple.
"""

import json
from collections import Counter, defaultdict
from itertools import combinations, product

INPUTS = range(16)
NONE = -1
PAIR_0 = tuple(combinations(range(4), 2))
PAIR_1 = tuple(combinations(range(5), 2))


def evaluate(circuit, x, flip=None):
    """Evaluate once, optionally inverting the value leaving gate 0 or 1."""
    p, q, ops = circuit
    wires = [(x >> i) & 1 for i in range(4)]
    for g, ((l, r), op) in enumerate(zip((p, q, (4, 5)), ops)):
        value = wires[l] | wires[r] if op else wires[l] & wires[r]
        wires.append(value ^ int(flip == g))
    return wires[-1]


def options(flippable):
    return frozenset(flippable) or frozenset([NONE])


def outside(table, x):
    return options(g for g in range(4) if table[x ^ (1 << g)] != table[x])


def scan():
    """Compute the input-output map, feasibility and full sets of valid gates."""
    rows = []
    for spec in product(PAIR_0, PAIR_1, product((0, 1), repeat=3)):
        y = tuple(evaluate(spec, x) for x in INPUTS)
        valid = tuple(options(g for g in (0, 1) if evaluate(spec, x, g) != y[x])
                      for x in INPUTS)
        can = tuple(NONE not in choices for choices in valid)
        rows.append((y, can, valid))
    return rows


def ceiling(rows, field):
    """Best decoder given only the truth table and the input, with ties allowed.

    All rows in the group have the same target, since the target is 1-y[x].
    Each possible action receives a vote from every row in which it is valid.
    """
    buckets = defaultdict(Counter)
    for y, can, valid in rows:
        for x in INPUTS:
            votes = buckets[y, x]
            if field == 'existence':
                votes.update([can[x]])
            elif field == 'internal':
                votes.update(valid[x])
            else:
                votes.update(outside(y, x))
    best = sum(max(v.values()) for v in buckets.values())
    n_per_table = Counter(y for y, _, _ in rows)
    conflict = [(y, x) for (y, x), v in buckets.items()
                if max(v.values()) < n_per_table[y]]
    return dict(best_correct=best, total=len(rows)*16, percent=100*best/(len(rows)*16),
                groups=len(buckets), groups_without_common_answer=len(conflict),
                tables_with_conflict=len({y for y, _ in conflict}))


def compatible_pairs(tables, task):
    """When the target is given, unequal current outputs imply different queries."""
    edges = []
    for i, j in combinations(range(len(tables)), 2):
        a, b = tables[i], tables[j]
        for x in INPUTS:
            if task != 'no_target' and a[x] != b[x]:
                continue
            left, right = outside(a, x), outside(b, x)
            ok = (left == right) if task == 'all_moves' else bool(left & right)
            if not ok:
                break
        else:
            edges.append((i, j))
    return edges


def main():
    rows = scan()
    tables = list(dict.fromkeys(y for y, _, _ in rows))
    assert len(rows) == 480 and len(tables) == 68
    # Circuit 0 and 1 differ only in the last connective.
    assert rows[0][0] == rows[1][0] and rows[0][1][0] != rows[1][1][0]
    sizes = {
        'exact_circuit': len(rows),
        'output': len(tables),
        'internal_feasibility': len({can for _, can, _ in rows}),
        'output_and_internal_feasibility': len({(y, can) for y, can, _ in rows}),
        'output_and_all_internal_moves': len({(y, valid) for y, _, valid in rows}),
    }
    assert list(sizes.values()) == [480, 68, 109, 264, 408]
    edges = compatible_pairs(tables, 'target')
    vertices = set().union(*edges)
    assert len(vertices) == len(edges) == 6
    assert not any(all(pair in edges for pair in combinations(triple, 2))
                   for triple in combinations(sorted(vertices), 3))
    assert any(set().union(*matching) == vertices for matching in combinations(edges, 3))
    # At most pairs can be merged, and three disjoint pairs are attainable.
    sizes['one_input_move_with_target'] = len(tables) - 3
    for mode in ('no_target', 'all_moves'):
        assert not compatible_pairs(tables, mode)
        sizes['input_move_' + mode] = len(tables)
    limits = {k: ceiling(rows, k) for k in ('input', 'internal', 'existence')}
    assert [v['best_correct'] for v in limits.values()] == [7680, 5604, 6504]
    assert [v['groups_without_common_answer'] for v in limits.values()] == [0, 712, 452]
    # Joint identifiability assumes a single code before the input is known.
    # It is not a lower bound on multi-module variable-length storage.
    print(json.dumps({
        'single_module_symbols': sizes,
        'fixed_width_bits': {k: (n-1).bit_length() for k, n in sizes.items()},
        'best_decoders_given_output_table': limits,
    }, indent=2))


if __name__ == '__main__':
    main()
