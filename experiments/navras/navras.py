"""One connected nine-part experiment. Python 3.10+, standard library.
The free update never receives a clock, a stage index or future observations.
"""
from collections import Counter, defaultdict
from dataclasses import dataclass
import csv
from functools import lru_cache
from pathlib import Path
from random import Random

ROOT = Path(__file__).resolve().parent
INPUT = ROOT / 'inputs'
OUT = ROOT / 'results'
N, END = 257, 512
MASK, CENTER = (1 << N) - 1, 1 << 128
DOSES = dict(zip('ABCDEF', (0,1,2,4,8,16)))


def read(name):
    with (INPUT / (name + '.csv')).open(encoding='utf-8',newline='') as f:
        yield from csv.DictReader(f)


def dump(name, rows):
    rows = iter(rows)
    first = next(rows)
    with (OUT / (name + '.csv')).open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f, list(first),lineterminator='\n')
        w.writeheader()
        w.writerow(first)
        w.writerows(rows)


def network(index):
    rng = Random(20261228 + index)
    w = [[0]*8 for i in range(8)]
    for i in range(8):
        for j in range(i+1,8):
            w[i][j] = w[j][i] = rng.choice((-1,1))
    return w


@lru_cache(None)
def sweeps(index):
    # A full sweep is a single time step. A site is assigned exactly once.
    w = network(index)
    table = []
    for h in range(256):
        z = h
        for j,row in enumerate(w):
            field = sum(a if z & (1<<k) else -a for k,a in enumerate(row))
            assert field != 0
            z = (z & ~(1<<j)) | (int(field>0)<<j)
        table.append(z)
    return tuple(table)


def settle(net,h):
    g = sweeps(net)
    steps = 0
    while g[h]!=h:
        h = g[h]
        steps += 1
        assert steps <= 28  # energy decreases by at least 2, total range <= 56
    return h,steps


def asato(demos):
    # Request the changes illustrated by the old/new pairs, preserving
    # context even where no change was requested.
    out = [0]*8
    for word,x,y in demos:
        for j in range(13):
            a = (x >> ((j-1)%13)) & 1
            b = (x >> j) & 1
            c = (x >> ((j+1)%13)) & 1
            change = ((x^y)>>j)&1
            out[4*a+2*b+c] += 1 if b ^ change else -1
    return tuple(out)


def narayanaya(old,delta):
    votes = tuple(u+v for u,v in zip(old,delta))
    return votes, sum((v>0)<<j for j,v in enumerate(votes))


@dataclass(frozen=True)
class Prepared:
    net:int
    prior:int
    rule:int
    h1:int
    light:int
    raw:int
    settled:int
    sweeps1:int
    sweeps2:int


def prepare(run, examples):
    m = len(examples)//2
    net = run % 128
    first = examples[:m]
    request = asato(first)                                 # 1
    votes,r1 = narayanaya((0,)*8,request)                  # 2
    h1,t1 = settle(net,first[-1][0] if first else 0)       # 3
    incoming = examples[m:]                                # 4 last input
    light = incoming[-1][0] if incoming else 0
    raw = h1 ^ light
    request = asato(incoming)                              # 5
    _,rule = narayanaya(votes,request)                     # 6
    quiet,t2 = settle(net,raw)                             # 7
    # Only the constants (net, rule) and one h are read by the free system.
    # The second h and preparation logs are carried only for paired comparisons.
    return Prepared(net,r1,rule,h1,light,raw,quiet,t1,t2)


def ring(x,rule,action=3):
    # 257 parallel bitwise updates. Action 3 uses both neighbours.
    l = (((x<<1)&MASK) | (x>>256)) if action&1 else 0
    r = ((x>>1) | ((x&1)<<256)) if action&2 else 0
    y = 0
    if rule & 1:   y |= ~(l|x|r)
    if rule & 2:   y |= (~l & ~x & r)
    if rule & 4:   y |= (~l & x & ~r)
    if rule & 8:   y |= (~l & x & r)
    if rule & 16:  y |= (l & ~x & ~r)
    if rule & 32:  y |= (l & ~x & r)
    if rule & 64:  y |= (l & x & ~r)
    if rule & 128: y |= (l & x & r)
    return y & MASK


def step(net,rule,h,x,port=1):
    """The ENTIRE transition used for stages 8 AND 9. No clock."""
    z = sweeps(net)[h]
    y = ring(x,rule)
    if (h^z) & port:
        y |= CENTER
    return z,y


def measure(net,rule,h,x=0,port=1,trace=None):
    """Observe one update (8), then continue the SAME map through 512 (9).
    Only shortcut an absorbing state proved by exact tuple equality.
    """
    start = (h,x)
    first = 0 if x else -1
    first_full = 0 if x==MASK else -1
    count0 = peak = x.bit_count()
    fixed_t = -1
    late_full = True
    pulses = 0
    strict = x == CENTER
    if trace is not None:
        trace.append((0,h,0,count0,x))
    for t in range(1,END+1):
        z,y = step(net,rule,h,x,port)
        pulse = int(bool((h^z)&port))
        pulses += pulse
        if t==1:
            fixed0 = int(start==(z,y))
            out1 = y.bit_count()
        m = y.bit_count()
        if trace is not None:
            trace.append((t,z,pulse,m,y))
        if y and first<0: first=t
        if y==MASK and first_full<0: first_full=t
        peak = max(peak,m)
        if t>=257 and m<N: late_full=False
        if t<=256 and m!=min(N,1+2*t): strict=False
        if (z,y)==(h,x) and fixed_t<0:
            fixed_t=t-1
            if trace is None:
                if m!=N: late_full=False
                if t<256 and m!=N: strict=False
                break
        h,x=z,y
    return dict(fixed0=fixed0,out1=out1,first=first,peak=peak,full_at=first_full,
                late_full=int(late_full),pulses=pulses,absorbed=fixed_t,
                final=y.bit_count(),strict=int(strict))


@lru_cache(None)
def learned_blank(rule,s):
    # Previous Yada-Emergence 'sum' controller, with no initial mark.
    # The current action summarizes all state needed for the next update.
    action = int(s[0])
    x = 0
    seen = {}
    while (x,action) not in seen:
        seen[x,action] = len(seen)
        y = ring(x,rule,action)
        assert y==0
        change = (y.bit_count()>x.bit_count()) - (y.bit_count()<x.bit_count())
        action = int(s[1+3*action+1+change])
        x = y
    return seen[x,action],len(seen)-seen[x,action]


def extra_checks():
    cases=[]
    for r in range(256):
        x = 0
        y = ring(x,r)
        z = ring(y,r)
        assert y == (MASK if r&1 else 0)
        assert z == (MASK if (r&1 and r&128) else 0)
        cases.append(dict(rule=r,at0=0,at1=y.bit_count(),at2=z.bit_count(),
                          classification='fixed_blank' if y==0 else ('jump_full' if z else 'alternating')))
    dump('all_rules',cases)
    # All 256 rules and all 2^9 initial states on a small independent ring.
    def tiny(x,r):
        return sum(((r >> sum(((x>>((j+d)%9))&1)*a for d,a in ((-1,4),(0,2),(1,1))))&1)<<j for j in range(9))
    out=[]
    for r in range(256):
        nxt = [tiny(x,r) for x in range(512)]
        fixed = [x for x,y in enumerate(nxt) if x==y]
        wrong = sum(nxt[nxt[x]] != x for x in fixed)
        out.append(dict(rule=r,states=512,fixed=len(fixed),left_fixed=wrong))
    dump('small_ring',out)
    print('9 sites:',sum(a['fixed'] for a in out),'fixed,',sum(a['left_fixed'] for a in out),'departures')


def load_examples():
    examples = defaultdict(list)
    for d in read('training'):
        run=int(d['run'])
        assert int(d['example']) == len(examples[run])+1
        examples[run].append(tuple(int(d[f]) for f in ('word','old_mask','new_mask')))
    assert len(examples)==4096 and all(len(a)==16 for a in examples.values())
    return examples


def main():
    OUT.mkdir(exist_ok=True)
    examples=load_examples()
    truth={(d['condition'],int(d['run'])):(int(d['rule']),int(d['perfect_marks'])) for d in read('runs')}
    ctrl={(d['condition'],int(d['run'])):(int(d['rule']),d['policy']) for d in read('selected')}
    assert len(truth)==len(ctrl)==24576
    data=[]; summary=[]; delayed=[]; traces=[]; ports=[]
    for key,n in DOSES.items():
        counts=Counter()
        sens=Counter()
        for run,ex in examples.items():
            p=prepare(run,ex[:n])
            r=p.rule
            assert r==truth[key,run][0]==ctrl[key,run][0] and r&1==0
            # Main trial; full quiet carries the learned rule and stable, often nonzero memory.
            full=measure(p.net,r,p.settled)
            assert full['fixed0'] and full['peak']==0
            # Only the ring is blank. No further changes made to this branch.
            raw=measure(p.net,r,p.raw)
            off=measure(p.net,r,p.raw,port=0)
            # Positive control; single mark added at t=0, never in main trials.
            seed=measure(p.net,r,p.settled,CENTER)
            assert seed['strict']==truth[key,run][1]
            assert off['peak']==0
            # No 4th stage signal and no new data: first stable state and first rule.
            nod=measure(p.net,p.prior,p.h1)
            assert nod['fixed0'] and nod['peak']==0
            transient,period=learned_blank(r,ctrl[key,run][1])
            quiet = raw['out1']==0
            wait = raw['first']>1
            assert not(wait and raw['fixed0'])
            if wait:
                delayed.append((raw['late_full'],raw['first'],key,-run,p))
            counts.update(dict(cases=1,learned_nonzero=int(r!=0),stable_nonzero=int(p.settled!=0),
                fixed=full['fixed0'],fixed_started=int(full['peak']>0),raw_fixed=raw['fixed0'],
                quiet01=int(quiet),hidden_moving=int(quiet and not raw['fixed0']),
                immediate=int(raw['first']==1),delayed=int(wait),delayed_peak_129=int(wait and raw['peak']>=129),
                delayed_held=int(wait and raw['late_full']),disconnected_started=int(off['peak']>0),
                seeded_strict=seed['strict'],seeded_held=seed['late_full'],no_light_started=int(nod['peak']>0),
                policy_fixed=int(period==1 and transient==0),policy_cycle=int(period>1),policy_started=0))
            counts['latest']=max(counts['latest'],raw['first'])
            data.append(dict(condition=key,dose=n,run=run,**p.__dict__,fixed0=full['fixed0'],
                fixed_peak=full['peak'],no_light_peak=nod['peak'],off_peak=off['peak'],
                seeded_strict=seed['strict'],seeded_held=seed['late_full'],
                policy_transient=transient,policy_period=period,**{'raw_'+k:v for k,v in raw.items()}))
            # Vary only the monitored wire in the alternative branch.
            for bit in range(8):
                alt=raw if bit==0 else measure(p.net,r,p.raw,port=1<<bit)
                sens[bit,'quiet']+=int(alt['out1']==0)
                sens[bit,'delayed']+=int(alt['first']>1)
                sens[bit,'held']+=int(alt['first']>1 and alt['late_full'])
                sens[bit,'latest']=max(sens[bit,'latest'],alt['first'])
        assert counts['quiet01']==counts['raw_fixed']+counts['hidden_moving']
        assert counts['immediate']+counts['quiet01']==4096
        summary.append(dict(condition=key,dose=n,**counts))
        print(key,dict(counts),flush=True)
        for bit in range(8):
            ports.append(dict(condition=key,bit=bit,**{i:sens[bit,i] for i in ('quiet','delayed','held','latest')}))
    dump('runs',data); dump('summary',summary); dump('port_sensitivity',ports)
    # Representative traces chosen after observing results: longest successful delay within F.
    candidates = [v for v in delayed if v[2]=='F' and v[0]]
    _,delay,key,neg_run,p=max(candidates)
    print('Example:',key,-neg_run,p,delay)
    for cond,h,x,port in [('fixed',p.settled,0,1),('visible',p.raw,0,1),
                          ('cut',p.raw,0,0),('seeded',p.settled,CENTER,1)]:
        seq=[]
        measure(p.net,p.rule,h,x,port,seq)
        for t,state,pulse,size,bits in seq:
            traces.append(dict(condition=key,run=-neg_run,branch=cond,t=t,
                     h=f'{state:08b}',pulse=pulse,marks=size,ring_hex=f'{bits:065x}'))
    dump('example',traces)
    extra_checks()

if __name__ == '__main__':
    main()
