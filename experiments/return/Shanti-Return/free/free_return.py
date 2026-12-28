"""No-cue attractor test (Python 3.10+, standard library). Run from any directory."""
import csv
from fractions import Fraction
from itertools import product
from math import comb
from pathlib import Path
from random import Random

N, NETWORKS, SEED = 8, 128, 20261228
HERE = Path(__file__).resolve().parent
X = range(1 << N)
MASKS = [[m for m in X if m.bit_count() == k] for k in range(N+1)]
ORDERS = {'forward':tuple(range(N)), 'reverse':tuple(reversed(range(N)))}


def network(i):
    rng = Random(SEED + i)
    w = [[0] * N for _ in range(N)]
    for u in range(N):
        for v in range(u + 1, N):
            w[u][v] = w[v][u] = rng.choice((-1, 1))
    return tuple(tuple(row) for row in w)


def spins(x):
    return [2*((x >> u) & 1)-1 for u in range(N)]


def energy(w, s):
    return -sum(w[u][v]*s[u]*s[v] for u in range(N) for v in range(u + 1, N))


def is_still(w, x):
    s = spins(x)
    return all(s[u]*sum(a*b for a, b in zip(row, s)) > 0 for u, row in enumerate(w))


def settle(w, x, order):
    """Only fixed weights, current state, and the global update order are available.
    Store the path for measurement only. No target, action history, or rewards.
    """
    s = spins(x)
    path = [x]
    old = energy(w, s)
    while True:
        changed = False
        for u in order:
            h = sum(a*b for a, b in zip(w[u], s))
            assert h % 2  # seven nonzero terms, no ties
            if s[u]*h < 0:
                s[u] = -s[u]
                x ^= 1 << u
                new = energy(w, s)
                assert new < old
                old = new
                path.append(x)
                changed = True
        if not changed:
            assert spins(x) == s and is_still(w, x)
            return tuple(path)


def write(name, header, rows):
    with (HERE / (name+'.csv')).open('w', newline='', encoding='utf-8') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(header.split())
        w.writerows(rows)


def dec(p):
    return format(float(p), '.10f')


def bits(x):
    return f'{x:08b}'


def measure(order_name):
    per_network, basins, witness = [], [], []
    metrics = {}
    for i in range(NETWORKS):
        w = network(i)
        paths = {x:settle(w,x,ORDERS[order_name]) for x in X}
        dest = {x:p[-1] for x,p in paths.items()}
        assert all(dest[x ^ 255] == (dest[x] ^ 255) for x in X)
        equilibria = sorted(set(dest.values()))
        assert equilibria == [x for x in X if is_still(w,x)]
        K = len(equilibria)
        assert K >= 2 and K % 2 == 0
        trans = {q:[dest[q ^ m] for m in MASKS[1]] for q in equilibria}
        for q in equilibria:
            basin = sum(dest[x] == q for x in X)
            counts = [sum(dest[q^m] == q for m in masks) for masks in MASKS]
            assert sum(counts) == basin
            basins.append([order_name,i,bits(q),basin]+counts)
            if not witness and 0 < counts[1] < N:
                for m in MASKS[1]:
                    p = paths[q^m]
                    witness.append([order_name,i,bits(q),m.bit_length()-1,bits(q^m),
                                    ' > '.join(map(bits,p)),bits(p[-1]),int(p[-1]==q)])
        def record(test, parameter, count, trials):
            key = (test,parameter)
            metrics.setdefault(key, []).append((count,trials))
            per_network.append([order_name,i,K,test,parameter,count,trials,dec(Fraction(count,trials))])

        for k,masks in enumerate(MASKS):
            assert len(masks)==comb(N,k)
            pairs = list(product(equilibria, masks))
            same = sum(dest[q^m] == q for q,m in pairs)
            record('flip',k,same,len(pairs))
            # No recovery if bits remain frozen: except k=0, all origins differ.
            if k == 0:
                assert same == len(pairs)
            if k>N//2:
                # For original q and complement -q, a single destination cannot be both.
                assert same+sum(dest[q^(m^255)]==q for q,m in pairs)<=len(pairs)

        all_resets = sum(dest[x] == q for q in equilibria for x in X)
        assert all_resets == 256
        record('reset','all',all_resets,K*256)

        # Exactly count every possible sequence of independent one-bit knocks.
        # After every knock, settle fully and use the resulting state for the next knock.
        final = [0]*9
        uninterrupted = [0]*9
        for origin in equilibria:
            dist = {origin:1}
            for t in range(1,9):
                new = {q:0 for q in equilibria}
                for q,c in dist.items():
                    for next_q in trans[q]:
                        new[next_q] += c
                assert sum(new.values()) == 8**t
                dist = new
                final[t] += dist[origin]
                uninterrupted[t] += trans[origin].count(origin)**t
        for t in (1,2,4,8):
            assert uninterrupted[t]<=final[t]
            record('repeated_final',t,final[t],K*8**t)
            record('repeated_every',t,uninterrupted[t],K*8**t)
    summary=[]
    for (test,param),pairs in metrics.items():
        equal = sum(Fraction(a,b) for a,b in pairs)/NETWORKS
        hits,denom = map(sum,zip(*pairs))
        summary.append([order_name,test,param,dec(equal),hits,denom,dec(Fraction(hits,denom))])
    return per_network,basins,witness,summary


def main():
    tables = [measure(name) for name in ORDERS]
    for j,(name,head) in enumerate([
        ('networks','order network_id fixed_points test parameter exact_return cases rate'),
        ('basins','order network_id fixed_state basin_size same_k0 same_k1 same_k2 same_k3 same_k4 same_k5 same_k6 same_k7 same_k8'),
        ('witness','order network_id original flipped_node post_shock path_by_bit_change destination returned'),
        ('summary','order test parameter network_mean_rate pooled_hits pooled_cases pooled_rate')]):
        rows = tables[0][j]+tables[1][j]
        write(name,head,rows)
    print((HERE/'summary.csv').read_text(encoding='utf-8'))


if __name__ == '__main__':
    main()
