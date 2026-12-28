"""Exploratory paired clock intervention on the same swapped test signals, GAM F.
An oracle keeps the clean trigger. It is available only for this diagnostic.
"""
import csv
import cmath
import math
from collections import Counter
from check_gam import ROOT, generate, rows
phi, _ = generate()
folder=ROOT/'results'

def read(on, origin, uniform=False):
    z = [0j,0j,0j]
    for i in on:
        waves = [cmath.exp(1j*math.tau*((i-origin)*r/32+j/phi))
                 for j,r in enumerate([1,phi,phi*phi])]
        w = 1 if uniform else 1+0.8*sum(x.real for x in waves)/3
        for j,v in enumerate(waves):
            z[j] += v*w
    p = z[0]*z[1]*z[2].conjugate()
    assert abs(p)>1e-8
    return p/abs(p)

def score(seq, y, centers, origin, flat=False):
    p = read(seq, origin, flat)
    delta=abs(p-centers[1-y])**2-abs(p-centers[y])**2
    assert abs(delta)>1e-10
    return int(delta>0)

def orient(seq, y):
    return sorted(47-x if y else x for x in seq)

def main():
    swaps = {(int(r['id']),int(r['example'])):(int(r['remove']),int(r['insert']))
             for r in rows(ROOT/'inputs'/'perturbation.csv')}
    observed = {(r['clock'],int(r['pattern']),int(r['trial']),int(r['true_direction'])):
                int(r['pred_ABCDEF'][-1]==r['true_direction']) for r in rows(folder/'decisions.csv')
                if r['test']=='swap' and r['clock'] in ['dense','flat']}
    agg = Counter()
    for r in rows(ROOT/'inputs'/'patterns.csv'):
        i=int(r['id'])
        base=set(map(int,r['dense_positions'].split()))
        clean=[orient(base,y) for y in (0,1)]
        # F has 16 identical local features per class after a reset.
        centers=[read(seq,seq[0]) for seq in clean]
        uniform=[read(seq,seq[0],True) for seq in clean]
        for j in range(32):
            a,b=swaps[i,j]
            for y in (0,1):
                seq=orient((base-{a})|{b}, y)
                old=clean[y][0]
                new=seq[0]
                actual=score(seq,y,centers,new)
                pinned=score(seq,y,centers,old)
                flat=score(seq,y,uniform,new,True)
                assert actual==observed['dense',i,j,y] and flat==observed['flat',i,j,y]
                agg[new!=old,actual,pinned,flat]+=1
    with (folder/'anchor.csv').open('w',newline='',encoding='utf-8') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(['anchor','n','observed_correct','oracle_correct','uniform_correct','rescued','lost'])
        for changed in (False,True):
            vals=[(a,b,c,n) for (m,a,b,c),n in agg.items() if m==changed]
            out=['changed' if changed else 'same',sum(n for a,b,c,n in vals),
                 sum(n*a for a,b,c,n in vals),sum(n*b for a,b,c,n in vals),sum(n*c for a,b,c,n in vals),
                 sum(n for a,b,c,n in vals if b>a),sum(n for a,b,c,n in vals if a>b)]
            print(out)
            w.writerow(out)
if __name__=='__main__':
    main()
