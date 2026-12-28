"""Hit a threshold before extinction vs. survive forever. Python 3.10+."""
from decimal import Decimal as D, localcontext
from math import comb
from pathlib import Path
import csv

N = 50
STARTS = (0,1,2,5,10,25,49,50)


def solve(p):
    # h[i] = sum_j P(i->j) h[j], with h[0]=0 and h[j>=50]=1.
    rows=[]
    for i in range(1,N):
        r=[comb(2*i,j)*p**j*(1-p)**(2*i-j) if j<=2*i else D(0)
           for j in range(2*N)]
        assert abs(sum(r)-1)<D('1e-161')
        rows.append(r)
    a=[[D(i==j)-r[j] for j in range(1,N)]+[sum(r[N:])]
       for i,r in enumerate(rows,1)]
    for i in range(N-1):
        t=max(range(i,N-1),key=lambda j:abs(a[j][i]))
        a[t],a[i]=a[i],a[t]
        w=a[i][i]
        a[i]=[x/w for x in a[i]]
        for j,row in enumerate(a):
            if i!=j and row[i]:
                a[j]=[x-row[i]*v for x,v in zip(row,a[i])]
    h=[D(0)]+[r[-1] for r in a]+[D(1)]*N
    assert all(x<=y for x,y in zip(h,h[1:]))
    for i,r in enumerate(rows,1):
        assert abs(sum(u*v for u,v in zip(r,h))-h[i])<D('1e-161')
    return h


def main():
    with localcontext() as ctx, Path(__file__).with_suffix('.csv').open('w',newline='',encoding='utf-8') as fp:
        ctx.prec=175
        w=csv.writer(fp,lineterminator='\n')
        w.writerow('p_label p lamps hit50 survive_forever hit_then_extinct extinction_given_hit extinction'.split())
        for label in ('0.45','0.50','0.55','1/phi','0.75','0.90'):
            p=(D(5).sqrt()-1)/2 if label=='1/phi' else D(label)
            h=solve(p)
            q=min(D(1),((1-p)/p)**2)
            for i in STARTS:
                survive=1-q**i
                gap=h[i]-survive
                assert 0<=gap<=h[i]*q**50+D('1e-160')
                cond=gap/h[i] if h[i] else None
                def fmt(v):
                    return '' if v is None else format(v,'.26g') if v else '0'
                row=[label,fmt(p),i,*map(fmt,(h[i],survive,gap,cond,q**i))]
                w.writerow(row)
                if i in (1,2,5,49): print(*row)
if __name__=='__main__':
    main()
