"""Reconstruct joint counts independently. Inspect propagation times for F on a line."""
from collections import Counter, defaultdict
import csv
from pathlib import Path
from check_yada import SEEDS, read_left

root = Path(__file__).resolve().parent / 'results'
def rows(file):
    with (root/(file+'.csv')).open(encoding='utf-8', newline='') as h:
        yield from csv.DictReader(h)

# Check the local time at handoff and combine repeated observations.
cases = defaultdict(Counter)
for r in rows('decisions'):
    clock, test, offset = r['clock'], r['test'], int(r['offset'])
    expected = {'start':48, 'external':48+int(r['start'])}.get(clock,48-int(r['first_dense']))
    assert offset == expected
    for c, p in zip('ABCDEF',r['pred_ABCDEF'],strict=True):
        cases[clock,test,c][offset,int(p),p==r['true_direction']] += 1
learning = defaultdict(Counter)
for r in rows('learned'):
    learning[r['condition']][tuple(int(r[k]) for k in ('rule','even_saved','odd_saved','all240'))] += 1
routes = {(v['world'],int(v['offset']),int(v['rule'])):v for v in rows('routes')}
checked = 0
for r in rows('summary'):
    c = r['condition']
    sums = Counter()
    for (t,p,ok),n in cases[r['clock'],r['test'],c].items():
        for (rule,e,o,all_ok),weight in learning[c].items():
            q = routes[r['world'],t,rule]
            joint = n * weight
            f,l,m = (int(q[k]) for k in ('full257','full513','layouts'))
            keep = (e,o)[p]
            sums['routes'] += joint
            sums['full257'] += joint*f
            sums['full513'] += joint*l
            sums['direction_full'] += joint*f*ok
            sums['payload_full'] += joint*f*ok*keep
            sums['payload_late'] += joint*l*ok*keep
            sums['wrong_propagated'] += joint*f*(not ok)*keep
            sums['transfer'] += joint*m*ok*all_ok
            sums['strict_transfer'] += joint*m*f*ok*all_ok
    assert sums['routes'] == int(r['routes']) == 16384 * 4096
    for k,x in sums.items():
        if k!='routes':
            den = sums['routes'] * (120 if k in ('payload_full','payload_late','wrong_propagated') else 1)
            assert abs(float(r[k])-x/den)<5.1e-13,(r,k)
    checked += 1
assert checked==96
print('All 96 end-to-end summary rows and clock handoffs verified.')

# All four learned F rules act as OR under either one-sided mask.
rules = {r[0] for r in learning['F']}
assert all(rule & 95 == 94 for rule in rules)
wave = [int(r['read_left']) for r in rows('wave')]
assert all(b==read_left(i) for i,b in enumerate(wave))
def first_at(offset, seeds, mode):
    x = sum(1<<s for s in seeds)
    mask = (1<<257)-1
    for t in range(1,1025):
        if mode=='gam':
            left = wave[offset+t-1]
        elif mode=='alternate':
            left = t%2
        elif mode=='fixed_left':
            left = 1
        else:
            raise ValueError(mode)
        x |= ((x<<1)&mask) if left else x>>1
        if x==mask:
            return t
    return 0

with (root/'timing.csv').open('w',newline='',encoding='utf-8') as h:
    w = csv.writer(h,lineterminator='\n')
    w.writerow(['test','offset','count','scheduler','read_left_first256','center','from32','from224','pair','triple','max_arrival'])
    for test in ['shift','swap']:
        offsets = Counter()
        for (offset,p,ok),n in cases['dense',test,'F'].items():
            offsets[offset] += n
        for mode in ['gam','alternate','fixed_left']:
            central, latest = Counter(), Counter()
            for offset,n in sorted(offsets.items()):
                times = [first_at(offset,s,mode) for s in SEEDS]
                early = sum(wave[offset:offset+256]) if mode=='gam' else 128 if mode=='alternate' else 256
                last = max(times) if all(times) else 0
                if mode=='gam':
                    for rule in rules:
                        q=routes['line',offset,rule]
                        assert int(q['first'])==times[0] and int(q['layouts'])==(0<last<=513)
                central[times[0]] += n
                latest[last] += n
                w.writerow([test,offset,n,mode,early,*times,last])
            print(test,mode,'center min/mean/max',min(central),sum(k*v for k,v in central.items())/16384,
                  max(central),'last of all 5',min(latest),max(latest),'(0 = incomplete)')
