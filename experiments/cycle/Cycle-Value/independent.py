"""Independent sample check of pair dynamics and leave-one-comparison-out probes.

Run from anywhere using Python 3.10+. By default, look beside this script for
results/matrices.csv and results/fields.csv. A directory argument may instead
point to the results directory itself, or to its parent. No output files.
"""
import argparse
import csv
from itertools import combinations, permutations
from pathlib import Path
from math import comb

ITEMS = tuple(range(4))
EDGES = tuple(combinations(ITEMS, 2))
BONDS = tuple(combinations(range(len(EDGES)), 2))
ORDERED = {
    tuple(1 if order.index(i) < order.index(j) else -1 for i,j in EDGES)
    for order in permutations(ITEMS)
}
STARTS = [tuple(1 if m & 1<<e else -1 for e in range(6)) for m in range(64)]
SAMPLE = {0, 7, 127, 999, 4095}
KEY = ("condition","dose","run","arm")
COUNTS = ("fixed","decided","rank","top","robust_rank","robust_top")

def require(ok, message):
    if not ok:
        raise ValueError(message)

def top(signs):
    wins = [0]*4
    for (i,j),s in zip(EDGES,signs):
        if s != 0:
            wins[i if s > 0 else j] += 1
    return wins.index(3) if 3 in wins else None

def check_matrix(k):
    """Return six counts, classifying exact cycles without a step cutoff."""
    links = [(i,j,v) for (i,j),v in zip(BONDS,k) if v]
    require(len(k) == len(BONDS), "Wrong number of bonds")
    def response(state):
        z = [0]*6
        for i,j,value in links:
            z[i] += value * state[j]
            z[j] += value * state[i]
        return tuple((v>0)-(v<0) for v in z)

    def settle(seed, omit=None):
        def cut(state):
            if omit is None:
                return state
            return state[:omit]+(0,)+state[omit+1:]
        state = cut(seed)
        visited = set()
        while state not in visited:
            visited.add(state)
            votes = response(state)
            nxt = cut(votes)
            if nxt == state:
                # The omitted channel cannot feed back, but may give a readout.
                return votes
            state = nxt
        return None

    counts = [0]*6
    for seed in STARTS:
        votes = settle(seed)
        if votes is None:
            continue
        counts[0] += 1
        counts[1] += 0 not in votes
        counts[2] += votes in ORDERED
        winner = top(votes)
        if winner is None:
            continue
        counts[3] += 1
        stable_order = votes in ORDERED
        stable_top = True
        for omit in range(6):
            withheld = settle(seed,omit)
            if withheld is None or top(withheld) != winner:
                stable_top = False
                stable_order = False
                break
            if withheld != votes:
                stable_order = False
        counts[4] += stable_order
        counts[5] += stable_top
    return tuple(counts)

def self_test():
    require(len(ORDERED)==24, "Enumeration of four-item orders")
    require(check_matrix([0]*15)==(64,0,0,0,0,0), "Empty network")
    require(check_matrix([1]+[0]*14)==(32,0,0,0,0,0), "One reciprocal link")
    # Off-diagonal Kij=vi*vj is a majority vote after changing coordinates.
    # Exactly balanced initial signs alternate in a two-cycle.
    n=64-comb(6,3)
    require(check_matrix([1]*15)==(n,)*6, "Transitive reference")
    # 0 wins, but 1 > 2 > 3 > 1. In reverse there is no top.
    v=(1,1,1,1,-1,1)
    require(check_matrix([v[i]*v[j] for i,j in BONDS])==(n,n,0,n//2,0,n//2),
            "Cyclic lower rank")

def compare(folder):
    if (folder/"results").is_dir():
        folder=folder/"results"
    def selected(name,cols):
        values={}
        strata=set()
        with (folder/name).open(newline="",encoding="utf-8-sig") as f:
            for row in csv.DictReader(f):
                key=tuple(row[field] for field in KEY)
                strata.add((key[0],key[1],key[3]))
                if int(row["run"]) in SAMPLE:
                    require(key not in values, f"Duplicate in {name}: {key}")
                    values[key]=tuple(int(row[c]) for c in cols)
        require(values and len(values)==len(strata)*len(SAMPLE),f"Sample coverage in {name}")
        return values
    matrices=selected("matrices.csv",[f"k{i}{j}" for i,j in BONDS])
    counts=selected("fields.csv",COUNTS)
    require(matrices.keys()==counts.keys(),"Matrix and result keys differ")
    for key,k in matrices.items():
        found=check_matrix(k)
        require(found==counts[key],f"{key} checked {found}, CSV {counts[key]}")
    print(f"Independent check passed for {len(matrices)} matrices, {len(matrices)*64} initial states.")

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder",nargs="?",type=Path,default=Path(__file__).resolve().parent)
    parser.add_argument("--self-test",action="store_true",help="Check the hand-built cases only")
    args=parser.parse_args()
    self_test()
    if args.self_test:
        print("Four hand-built cases passed.")
    else:
        compare(args.folder)
