"""Verify results by independent full-sweep transitions and examine weighting."""
from collections import Counter
import csv
from math import comb
from free_return import HERE, N, X, NETWORKS, ORDERS, network


def sweep(w, x, order):
    # Unweighted count of neighbors currently supporting a + spin.
    for i in order:
        support = sum(((x >> j) & 1) == (w[i][j] == 1) for j in range(N) if i != j)
        if support >= 4:
            x |= (1 << i)
        else:
            x &= ~(1 << i)
    return x


def sinks(w, order):
    step = [sweep(w,x,order) for x in X]
    finals = []
    for x in X:
        for _ in range(29):
            if step[x] == x:
                break
            x = step[x]
        else:
            raise AssertionError("limit")
        finals.append(x)
    return finals


def read(name):
    with (HERE / (name+'.csv')).open(encoding='utf-8') as source:
        return list(csv.DictReader(source))


def main():
    records = {(r['order'],int(r['network_id']),int(r['fixed_state'],2)):r for r in read('basins')}
    table = {(r['order'],r['test'],r['parameter']):r for r in read('summary')}
    matched = Counter()
    counts = Counter()
    alt = Counter()
    for i in range(NETWORKS):
        w = network(i)
        a,b = [sinks(w,ord_) for ord_ in ORDERS.values()]
        assert set(a)==set(b)
        count = len(set(a))
        for order,d in zip(ORDERS,(a,b)):
            c = Counter(d)
            for k,n in c.items():
                r = records.pop((order,i,k))
                assert n==int(r['basin_size'])
                yes = Counter((x^k).bit_count() for x in X if d[x]==k)
                for shock in range(N+1):
                    assert yes[shock] == int(r['same_k'+str(shock)])
                    counts[order,shock] += yes[shock]/count/comb(N,shock)
                    alt[order,shock] += yes[shock]*n/256/comb(N,shock)
            counts[order,'all'] += 1/count
            alt[order,'all'] += sum(n*n for n in c.values())/256**2
        for k in set(a):
            for j in range(N):
                x=k^(1<<j)
                matched[a[x]==k,b[x]==k]+=1/count/8
    assert not records
    for (order,param),total in counts.items():
        key=(order,'reset' if param=='all' else 'flip',str(param))
        assert abs(float(table[key]['network_mean_rate']) - total/NETWORKS) <= 5.1e-11
    print("All basin and one-time shock results verified.")
    print("One bit by outcome pair (forward, reverse)")
    print({k:round(v/NETWORKS,8) for k,v in matched.items()})
    print("Alternate weighting by uniform initial states")
    print({k:round(v/NETWORKS,8) for k,v in alt.items()})


if __name__ == '__main__':
    main()
