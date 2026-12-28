"""Exploratory ratio sensitivity in GAM only, dense trigger, 16 examples per class.

Run python -B check_ratio.py after producing results/gam.csv. Each ratio r
changes both the three frequencies (1, r, r²)/32 and the phase offsets j/r.
This is a shared-input, two-way classification comparison, not a downstream run.
"""
import csv
import math
from collections import Counter
from check_gam import ROOT, N, TESTS, generate, inputs, require, rows, score_one, table


def trial(data, ratio):
    waves = table(ratio, flat=False)
    correct, ties, total = Counter(), Counter(), Counter()
    for seq, train, cases in data:
        feats = [score_one(seq, t, "dense", waves) for t in train]
        centers = [sum(pair[i] for pair in feats) / len(feats) for i in range(2)]
        for kind, t, pos in cases:
            pair = score_one(pos, t, "dense", waves)
            for i, x in enumerate(pair):
                delta = abs(x - centers[1 - i])**2 - abs(x - centers[i])**2
                ties[kind] += int(abs(delta) <= 1e-10)
                correct[kind] += int(delta > 1e-10)
                total[kind] += 1
    for key in TESTS:
        require(total[key] == N, (key, total[key]))
        yield key, correct[key], ties[key], total[key], (correct[key] + .5 * ties[key]) / N


def main():
    phi, _ = generate()
    data = list(inputs(ROOT / "inputs"))
    folder = ROOT / "results"
    reference = {r["test"]: r for r in rows(folder / "gam.csv")
                 if r["clock"] == "dense" and r["condition"] == "F"}
    require(set(reference) == set(TESTS), "Missing dense F reference rows.")
    settings = (("1.50", 1.5), ("1.60", 1.6), ("phi", phi),
                ("1.64", 1.64), ("sqrt3", math.sqrt(3)), ("2.00", 2.0))
    output = []
    for name, r in settings:
        for key, correct, ties, total, acc in trial(data, r):
            if name == "phi":
                ref = reference[key]
                require(int(ref["total"]) == total and int(ref["ties"]) == ties and
                        round(float(ref["accuracy"]) * 2 * N) == correct * 2 + ties,
                        ("generated phi mismatch", key, acc, ref))
            output.append((name, r, "dense", "F", key, correct, ties, total, acc))
            print(f"{name:>7}  {key:5}  {acc:.6%}  ties={ties}")
    with (folder / "ratio.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow("label ratio clock condition test correct ties total accuracy".split())
        w.writerows(output)
    print("Generated phi matches the original dense F result on both tests.")


if __name__ == "__main__":
    main()
