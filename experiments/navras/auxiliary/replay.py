"""Fixed map, repeated from start to finish. No clock or reward.
Run with Python >= 3.10. Only the standard library is needed."""
import csv
from collections import Counter, defaultdict
from random import Random
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ORDERS = {"forward": range(8), "reverse": range(7, -1, -1)}
MASKS = {k: [m for m in range(1,256) if m.bit_count()==k] for k in (1,4,8)}
CENTER = 1 << 128
FULL = (1<<257)-1

def matrix(i):
    r = Random(20261228+i)
    w = [[0]*8 for _ in range(8)]
    for u in range(8):
        for v in range(u+1,8):
            w[u][v] = w[v][u] = r.choice((-1,1))
    return w

def sweep(w, x, order):
    for u in order:
        h = sum(a * (1 if x >> j & 1 else -1) for j,a in enumerate(w[u]))
        assert h % 2 == 1
        x = (x & ~(1 << u)) | (int(h > 0) << u)
    return x

def energy(w, x):
    return sum(w[i][j]*(1 if ((x>>i)^(x>>j))&1 else -1)
               for i in range(8) for j in range(i+1,8))

def step(w, x, y, order, mask):
    # Constant coupling at every step, including t=0. 'y' is a 257-bit ring.
    left = ((y << 1) & FULL) | (y >> 256)
    right = (y >> 1) | ((y & 1) << 256)
    return sweep(w, x, order), y | left | right | (CENTER if x & mask else 0)

def save(filename, header, rows):
    with (ROOT/(filename+'.csv')).open('w', newline='', encoding='utf-8') as f:
        wr = csv.writer(f, lineterminator='\n')
        wr.writerow(header.split())
        wr.writerows(rows)

def run():
    expected = defaultdict(dict)
    with (ROOT/'basins.csv').open(encoding='utf-8') as f:
        for row in csv.DictReader(f):
            expected[row['order'],int(row['network_id'])][int(row['fixed_state'],2)] = int(row['basin_size'])
    latest, summary, dist = {}, {}, defaultdict(Counter)
    for name, order in ORDERS.items():
        for k in MASKS:
            summary[name,k] = Counter()
        for index in range(128):
            w = matrix(index)
            nxt = [sweep(w,x,order) for x in range(256)]
            e = [energy(w,x) for x in range(256)]
            assert all(x==b or e[b]<e[x] for x,b in enumerate(nxt))
            basins = Counter()
            for x in range(256):
                path = [x]
                while nxt[path[-1]] != path[-1]:
                    path.append(nxt[path[-1]])
                basins[path[-1]] += 1
                assert len(path) <= 29
                for k, masks in MASKS.items():
                    key = name,k
                    counts = summary[key]
                    for mask in masks:
                        if x & mask:
                            continue
                        counts['initial_zero']+=1
                        if len(path)==1:
                            counts['full_fixed']+=1
                            z = step(w,x,0,order,mask)
                            assert z == (x,0)
                            counts['left_full_fixed'] += int(step(w,*z,order,mask) != z)
                        first = next((t for t,z in enumerate(path) if z&mask), None)
                        if first is None:
                            counts['never']+=1
                            continue
                        assert first>0 and len(path)>1
                        dist[key][first]+=1
                        if key not in latest or first>latest[key][0]:
                            latest[key] = first,index,x,mask
            assert basins==expected[name,index]
    results, events, traces = [], [], []
    for key, counts in summary.items():
        name,k = key
        d = dist[key]
        assert counts['initial_zero']==len(MASKS[k])*128*(1<<(8-k))
        assert counts['initial_zero']==counts['never']+sum(d.values())
        results.append([name,k,counts['initial_zero'],counts['full_fixed'],counts['left_full_fixed'],counts['never'],d[1],
                        sum(d.values())-d[1],counts['initial_zero']-d[1],max(d,default=0)])
        for t,n in sorted(d.items()):
            events.append([name,k,t,n])
        if key not in latest:
            continue
        first,index,x,mask = latest[key]
        w,order,y = matrix(index),ORDERS[name],0
        for t in range(first+131):
            new = step(w,x,y,order,mask)
            assert y.bit_count()==max(0,min(257,2*(t-first)-1))
            traces.append([name,k,index,format(mask,'08b'),first,t,format(x,'08b'),energy(w,x),
                           format(x&mask,'08b'),int(bool(x&mask)),y.bit_count(),int((x,y)==new)])
            x,y = new
        assert new==step(w,x,y,order,mask) and y==FULL
    save('summary','order observed_bits initial_zero full_fixed left_full_fixed never_nonzero first_at_1 first_after_1 zero_at_0_and_1 latest_first_t',results)
    save('events','order observed_bits first_nonzero_t count',events)
    save('longest','order observed_bits network_id mask first_nonzero_t t state energy masked output ring_count full_fixed',traces)
    for row in results:
        print(*row)

if __name__=='__main__':
    run()
