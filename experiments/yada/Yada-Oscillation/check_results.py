"""Recompute main and paired outcomes from exported demos (Python 3.10+)."""
import csv
from collections import Counter, defaultdict
from functools import cache
from pathlib import Path

BASE = Path(__file__).resolve().parent / "results"
N = 4096
DOSES = dict(zip("ABCDEF", [0, 1, 2, 4, 8, 16]))
MASK = (1 << 13) - 1
if not __debug__:
    raise SystemExit("Do not run with -O. Checks require assertions.")


def rows(name):
    with (BASE / (name + ".csv")).open(encoding="utf-8", newline="") as stream:
        yield from csv.DictReader(stream)


@cache
def demo(old, new):
    left = ((old << 1) | (old >> 12)) & MASK
    right = (old >> 1) | ((old & 1) << 12)
    assert new == (old | left | right)
    assert 1 <= old.bit_count() <= 5
    seen = 0
    for i in range(13):
        pattern = 4 * (left >> i & 1) + 2 * (old >> i & 1) + (right >> i & 1)
        if pattern:
            seen |= 1 << pattern
    return seen


def bit(f, x):
    return f if f < 2 else (x >> ((f - 2) // 2) & 1) ^ (f & 1)


# Bit i of a truth table is its output on byte i.
maps = [sum(bit(f, x) << x for x in range(256)) for f in range(18)]
truth = maps[2::2]
universe = (1 << 256) - 1
data = defaultdict(list)
for r in rows("training"):
    series = data[int(r["run"])]
    assert int(r["example"]) == len(series) + 1
    series.append((int(r["word"]), demo(int(r["old_mask"]), int(r["new_mask"]))))
assert len(data) == N and all(len(a) == len(set(x for x, _ in a)) == 16 for a in data.values())
counts = defaultdict(Counter)
details = {}
for r in rows("runs"):
    if r["mode"] != "varied":
        continue
    c, i = r["condition"], int(r["run"])
    k = DOSES[c]
    rule = trained = 0
    for x, seen in data[i][:k]:
        trained |= 1 << x
        rule |= seen
    assert int(r["rule"]) == rule
    heldout = universe ^ sum(1 << x for x, _ in data[i])
    assert heldout.bit_count() == 240
    wrong = 0
    for j, f in enumerate(bytes.fromhex(r["features"])):
        wrong |= maps[f] ^ truth[j]
        if not (truth[j] & trained):
            assert f == 0
        elif (truth[j] & trained) == trained:
            assert f == 1
    assert not wrong & trained
    correct = 240 - (wrong & heldout).bit_count()
    assert correct == int(r["words_ok"])
    good = rule in (222, 254)
    transfer = rule == 254 and correct == 240
    assert int(r["perfect_origin"]) == good
    assert int(r["transfer_inputs"]) == (correct if rule == 254 else 0)
    assert (c, i) not in details
    details[c, i] = rule, good, transfer, correct
    counts[c].update(n=1, grew=good, transfer=transfer)
assert len(details) == 6 * N
for r in rows("paired"):
    if r["mode"] == "varied":
        a = counts[r["condition"]]
        assert a["n"] == N and a["transfer"] == int(r["both"])
        assert a["grew"] == int(r["both"]) + int(r["amplify_only"])
        assert int(r["transfer_only"]) == 0
for r in rows("handoff_runs"):
    c, i = r["condition"], int(r["run"])
    rule, good, transfer, _ = details[c, i]
    assert int(r["mixed_pass"]) == transfer and int(r["rule"]) == rule
    assert int(r["seen_111"]) == rule >> 7
    eligible = 0 < int(r["initial"]) < 13
    counts[c].update(eligible=eligible, late=eligible and int(r["min_late"]) == 13,
                     died=int(r["first_zero"]) > 0)
for r in rows("handoff"):
    a = counts[r["condition"]]
    assert a["eligible"] == int(r["eligible"]) and a["late"] == int(r["full_late_from_partial"])
    assert a["died"] == int(r["ever_extinct"])
    print(r["condition"], dict(a))
recheck = defaultdict(Counter)
for r in rows("matched"):
    arm = r["arm"]
    rule, good, transfer, correct = details["F", int(r["run"])]
    before, after = int(r["old_mask"]), int(r["new_mask"])
    assert before.bit_count() == 5 and after.bit_count() == 11
    extra = demo(before, after)
    assert extra == {"control": 94, "with111": 222}[arm]
    updated = rule | extra
    assert rule == int(r["rule_before"]) and updated == int(r["rule_after"])
    assert updated in (222, 254) or arm == "control"
    assert int(r["strict_origin"]) == (updated in (222, 254))
    assert int(r["transfer_all"]) == (updated == 254 and correct == 240)
    recheck[arm].update(n=1, grew=int(r["strict_origin"]), transfer=int(r["transfer_all"]),
                        rescued=int(r["strict_origin"]) and not good)
for key, a in recheck.items():
    assert a["n"] == N
    print(key, dict(a))
assert len(recheck) == 2
keys = []
for r in rows("designed"):
    assert demo(int(r["old_mask"]), int(r["new_mask"])) == 254
    keys.append(int(r["word"]))
columns = [sum(((x >> j) & 1) << t for t, x in enumerate(keys)) for j in range(8)]
assert len(keys) == 5 and len({min(x, x ^ 31) for x in columns} - {0}) == 8
print("Verified 24,576 main fits, 8,192 matched fits and the five designed examples.")
