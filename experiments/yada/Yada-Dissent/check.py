"""Audit the saved rules and summaries without reusing Rust's scoring code."""
import csv
from collections import Counter, defaultdict
from pathlib import Path

RESULTS = Path(__file__).resolve().parent / "results"
DOSES = dict(zip("ABCDEF", (0, 1, 2, 4, 8, 16)))
RUNS = 4096


def cases(world, errors):
    for y in (0, 1):
        for mask in errors:
            advice, own, cue = (y ^ ((mask >> bit) & 1) for bit in (2, 1, 0))
            yield 4 * advice + 2 * own + (cue ^ world), y


def ideal(world):
    truth = dict(cases(world, (0, 4, 2, 1)))
    assert len(truth) == 8
    # Both the teacher and the recipient err while the cue stays correct.
    assert all(truth[index] != y for index, y in cases(world, (6,)))
    return sum(y << index for index, y in truth.items())


# Truth columns indexed by feature code. Each column covers all 256 symbols.
columns = [bytes([k]) * 256 for k in (0, 1)]
for bit in range(8):
    for invert in (0, 1):
        columns.append(bytes(((x >> bit) & 1) ^ invert for x in range(256)))


def preserves(features):
    code = bytes.fromhex(features)
    assert len(features) == 16 and len(code) == 8 and max(code) < len(columns)
    return all(columns[f] == columns[2 + 2 * bit] for bit, f in enumerate(code))


def rows(name):
    with (RESULTS / name).open(encoding="utf-8", newline="") as src:
        yield from csv.DictReader(src)


def recount():
    target = (ideal(0), ideal(1))
    data = {}
    for row in rows("lineage.csv"):
        c, run, g = row["condition"], int(row["run"]), int(row["generation"])
        key = (c, run, g)
        assert int(row["dose"]) == DOSES[c] and 0 <= run < RUNS and 1 <= g <= 3, key
        assert key not in data, key
        rule = int(row["rule"])
        base = preserves(row["features"]) and rule == 254
        assert 0 <= rule <= 255 and int(row["base"]) == base, key
        tests = []
        for name in ("judge", "obey", "shuffle"):
            pair = tuple(int(row[name + w]) for w in "01")
            assert all(0 <= mask <= 255 for mask in pair), key
            tests.append(pair == target)
        data[key] = (rule, base, *tests, int(row["native_bad"]), int(row["native_fixed"]))

    totals = defaultdict(Counter)
    for c in DOSES:
        for run in range(RUNS):
            parent = 254
            linked = judge_linked = True
            for g in range(1, 4):
                key = (c, run, g)
                rule, base, judge, obey, shuffle, bad, fixed = data[key]
                assert rule & ~parent == 0, key
                wrong = parent ^ 254
                corrected = wrong & ~(rule ^ 254)
                assert bad == wrong.bit_count() and fixed == corrected.bit_count() == 0, key
                both = base and judge
                linked &= both
                judge_linked &= judge
                totals[c, g].update(n=1, base=base, judge=judge, both=both, linked=linked,
                                    judge_linked=judge_linked, obey=obey, shuffle=shuffle,
                                    raw_flawed=bad > 0, raw_repaired=fixed > 0)
                parent = rule
    assert [totals[c, 1]["base"] for c in DOSES] == [0, 0, 0, 7, 2041, 3523]
    return totals


def main():
    if not __debug__:
        raise RuntimeError("Run without -O to enable checks")
    totals = recount()
    for row in rows("summary.csv"):
        c, g = row["condition"], int(row["generation"])
        assert int(row["dose"]) == DOSES[c]
        for metric, expected in totals.pop((c, g)).items():
            assert int(row[metric]) == expected, (c, g, metric, row[metric], expected)
    assert not totals, list(totals)
    print("OK: 73,728 lineage rows, 18 summaries, payloads, paired worlds and double errors")


if __name__ == "__main__":
    main()
