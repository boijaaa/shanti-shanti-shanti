"""Independent finite checks: exact ranks, recovery, single pulses, summary and example traces."""
from collections import Counter,defaultdict
from pathlib import Path
from contextlib import redirect_stdout
from itertools import groupby
from csv import DictReader
from independent import BONDS, EDGES, ORDERED, STARTS
from summary import save,D
import initial_order

def rows(name):
    with (D/(name+'.csv')).open(encoding='ascii',newline='') as f:
        yield from DictReader(f)
def key(r):return (r['condition'],r['arm'])
def signs(a):return ''.join({1:'+',-1:'-',0:'.'}[v] for v in a)
def name(a):
    w=[0]*4
    for (i,j),v in zip(EDGES,a):
        if v:w[i if v>0 else j]+=1
    return ''.join('PQRS'[w.index(i)] for i in [3,2,1,0]) if sorted(w)==[0,1,2,3] else ''
def evaluate(K):
    links=[(i,j,k) for (i,j),k in zip(BONDS,K) if k]
    def move(a):
        z=[0]*6
        for i,j,k in links:z[i]+=a[j]*k;z[j]+=a[i]*k
        return tuple((v>0)-(v<0) for v in z)
    def path(seed,hidden=6):
        def mask(a):return tuple(x if i!=hidden else 0 for i,x in enumerate(a))
        current=mask(seed)
        seen=set()
        while current not in seen:
            seen.add(current)
            yield current
            result=move(current)
            if mask(result)==current:
                yield result
                return
            current=mask(result)
        yield None
    def settle(seed,hidden=6):return list(path(seed,hidden))[-1]
    return path,settle
def flip(a,i):return tuple(-s if j==i else s for j,s in enumerate(a))
def pulse(i):return tuple((1 if i%2==0 else -1) if j==i//2 else 0 for j in range(6))
def check_single(K):
    path,settle=evaluate(K)
    z=Counter()
    for i in range(12):
        a=pulse(i)
        b=settle(a)
        if b not in ORDERED:continue
        assert name(b)
        z['single_rank']+=1
        ok=all(settle(a,j)==b for j in range(6) if j!=i//2)
        recovery=all(settle(flip(b,j))==b for j in range(6))
        z['single_rank_five']+=ok
        z['single_rank_repair']+=recovery
        z['single_rank_both']+=ok and recovery
    return z
def main():
    if not __debug__:raise ValueError('Run without -O')
    with (D/'origin.csv').open('w',encoding='ascii',newline='\n') as g:
        with redirect_stdout(g):initial_order.verify(D)
    s={key(r):r for r in rows('summary')}
    e={key(r):r for r in rows('extra')}
    n=Counter()
    traces=[]
    audited=0
    for m,r,v in zip(rows('matrices'),rows('fields'),rows('additional'),strict=True):
        assert key(m)==key(r)==key(v) and m['run']==r['run']==v['run']
        t=key(m)
        K=tuple(int(m[f'k{i}{j}']) for i,j in BONDS)
        assert int(r['run'])==n[t]
        n[t]+=1
        assert int(r['rank'])<=int(r['decided'])<=int(r['fixed'])<=64
        assert int(r['robust_rank'])<=int(r['same_six']) and int(r['rank_and_repaired'])<=int(r['robust_rank'])
        assert int(v['from_unranked'])==int(r['created_rank']) and int(v['no_top'])==32
        assert int(v['single_rank_both'])<=int(v['single_rank_five'])<=int(v['single_rank'])<=12
        assert int(v['single_rank_both'])<=int(v['single_rank_repair'])<=int(v['single_rank'])
        assert int(v['single_rank_both'])<=int(v['single_same_both'])
        assert int(v['single_rank_both'])%2==0
        if int(v['single_rank_both']) or int(m['run']) in (0,7,127,999,4095):
            z=check_single(K)
            audited+=1
            for k in ['single_rank','single_rank_five','single_rank_repair','single_rank_both']:
                assert int(v[k])==z[k],(t,v['run'],k,z,v)
        if m['arm']=='linked' and (m['condition'],m['run']) in [('B','75'),('F','1076'),('F','1698')]:
            path,settle=evaluate(K)
            for i in [6,7] if t[0]=='F' else [0,1,2,3]:
                a=STARTS[(11,52)[i-6] if m['run']=='1076' else (15,48)[i-6]] if t[0]=='F' else pulse(i)
                b=settle(a)
                assert b in ORDERED
                for step,vals in enumerate(list(path(a))[:-1]):
                    traces.append(dict(condition=t[0],run=m['run'],seed=signs(a),step=step,state=signs(vals),order=name(vals)))
                if t[0]=='B':
                    assert all(settle(flip(b,j))==b for j in range(6))
                    if i<2:assert all(settle(a,j)==b for j in range(1,6))
                else: assert a==b
    save('traces',traces)
    assert len(s)==len(e)==len(n)==24 and set(n.values())=={4096}
    z={r['condition']:r for r in rows('origin')}
    for c in 'ABCDEF':
        t=c,'linked'
        assert int(s[t]['robust_rank'])==sum(int(z[c][k]) for k in ['same','changed','from_cycle'])
        assert int(z[c]['from_cycle'])==int(e[t]['from_unranked_robust'])
        assert int(e[c,'visible']['possible'])==0
        assert int(s[c,'balanced']['rank'])==0
    for r in rows('worlds'):
        assert int(r['marks'])==3*246912+16640
        assert r[r['option']]=='0'
    print(f'Checked {sum(n.values())} rows, {audited} matrices on 12 single pulses, all linked omission successes on 64 starts.')
if __name__=='__main__':main()
