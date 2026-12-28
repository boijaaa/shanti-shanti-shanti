"""Independent verification of the intervention and the paired replay."""
from pathlib import Path
from collections import Counter
import csv
D=Path(__file__).resolve().parent/'results'
def read(file):
    with (D/(file+'.csv')).open() as f:yield from csv.DictReader(f)
def key(r):return r['condition'],int(r['run'])
def outcome(t,c,w,q):
    return int(format(t[2*w+(c>>2)],'08b')[7-q])
def full(t):
    a=b=0
    for w in (0,1):
        for c in range(8):
            y=int(c!=0)
            for m in (0,1,2,4):
                a+=outcome(t,c,w,(7*y)^w^m)==y
            if c in (5,7):
                b+=outcome(t,c,w,1^w)==1
    return a,b
data={}
for r in read('recheck'):
    if r['generation']=='3' and r['arm']=='left':
        data[key(r)]=tuple(int(r[x]) for x in ('t00','t01','t10','t11'))
assert len(data)==6*4096
counts=Counter()
for row in read('intervention'):
    k=key(row)
    n=int(row['n_changed'])
    T=data.pop(k)
    # The recipient can only have acquired the 1 in 001 / inverted 000
    # from the specific demonstrations that were changed to 0.
    assert (n>0)==bool((T[1]&2)|(T[3]&1))
    muted=(T[0],T[1]&253,T[2],T[3]&254)
    normal,x=full(T)
    assert full(muted)==(normal,0)
    assert (normal+x==68)==int(row['g3_pass'])
    assert int(row['normal64_cut'])==normal
    assert not int(row['held101_2_cut']) and not int(row['g3_cut_pass'])
    counts[k[0]]+=int(normal+x==68)
assert not data
for r in read('recheck_summary'):
    if r['arm']=='left' and r['generation']=='3':
        assert counts[r['condition']]==int(r['all68'])
for r in read('matched'):
    if r['signal'] in ('copy','raw'):assert int(r['twice'])==0
    if r['condition']=='F' and r['signal']=='right':
        assert [int(r[k]) for k in ('chance2','twice')]==[571,492]
print('OK: 24,576 counterfactuals and paired replication')
