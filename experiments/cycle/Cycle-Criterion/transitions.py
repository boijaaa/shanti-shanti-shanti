"""Reconstruct all initial-to-final transitions in the original Shift method."""
from collections import Counter
import csv
from pathlib import Path
from reach import SCORE, OUT, GROWS

def main():
    bins=Counter()
    with (OUT/'trials.csv').open(encoding='utf-8',newline='') as f:
        for row in csv.DictReader(f):
            if (row['proposal'],row['judge'])==('shift','fixed'):
                bins[row['condition'],int(row['dose']),int(row['initial']),int(row['final'])]+=1
    assert all(sum(n for (c,_,_,_),n in bins.items() if c==k)==4096 for k in 'ABCDEF')
    with (OUT/'transitions.csv').open('w',encoding='utf-8',newline='') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow('condition dose initial final runs score_before score_after full_before full_after errors_before errors_after'.split())
        for (c,n,r,t),count in sorted(bins.items()):
            w.writerow([c,n,r,t,count,SCORE[r],SCORE[t],int(GROWS[r]),int(GROWS[t]),
                        (254^r).bit_count(),(254^t).bit_count()])
    # Compare the full trajectories, not just the total numbers of marks.
    x=y=[0]*128+[1]+[0]*128
    def advance(a,r):
        return [(r>>(a[i-1]*4+2*a[i]+a[(i+1)%257]))&1 for i in range(257)]
    for _ in range(512):
        x,y=advance(x,222),advance(y,254)
        assert x==y
    two=[0]*127+[1,0,1]+[0]*127
    assert [advance(two,r)[128] for r in [222,254]]==[0,1]
    with (OUT/'lessons.csv').open(encoding='utf-8',newline='') as f:
        observed={row['run']:int(row['v101']) for row in csv.DictReader(f) if row['condition']=='F'}
    with (OUT/'late.csv').open(encoding='utf-8',newline='') as f:
        counts=[observed[x['run']] for x in csv.DictReader(f) if x['condition']=='F' and x['start']=='126']
    assert (len(counts),min(counts),max(counts))==(127,5,19)
    print('Verified 512 matching steps, 101 split, and 127 original lesson histories.')

if __name__=='__main__':
    main()
