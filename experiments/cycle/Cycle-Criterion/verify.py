"""Verify the scalar forecast results, reproduce approvals, and test equivalent choices."""
from collections import Counter,defaultdict
from functools import lru_cache
from itertools import product
from reach import SCORE, GROWS, RING, ALL, rotate, OUT
from check_primary import records, options, check
import csv
def hist(r):
    x=1<<(RING//2)
    tally=[0]*8
    def masks(x):
        a=[ALL]
        for z in rotate(x,-1),x,rotate(x,1):
            a=[v for b in a for v in (b&~z,b&z)]
        return a
    a=masks(x)
    for _ in range(512):
        x=sum(v for i,v in enumerate(a) if r&(1<<i))
        a=masks(x)
        for k,v in enumerate(a):tally[k]+=v.bit_count()
    return tally
H=[hist(i) if i%2==0 else [0]*8 for i in range(256)]
V=[[sum(n for i,n in enumerate(h) if e>>i&1) for h in H] for e in range(256)]
assert tuple(V[204])==SCORE and H[222]==H[254]
@lru_cache(None)
def winners(cands):
    return tuple(max(cands,key=v.__getitem__) for v in V)
@lru_cache(maxsize=80000)
def nxt(r,v):
    return winners(tuple(dict.fromkeys((r,)+tuple(i for i in options(r,v,'shift') if i%2==0))))
def trace(r,v,e,k):
    x=[r]
    for _ in range(k):
        b=nxt(r,v)[e]
        if b==r:
            x.extend([r]*(k+1-len(x)))
            break
        r=b
        x.append(r)
    return x
def dump(name,columns,rows):
    with (OUT/(name+'.csv')).open('w',newline='') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(columns.split());w.writerows(rows)
def audit():
    meta=iter(records('self'))
    event=iter(records('switches'))
    logs=iter(records('lessons'))
    rc=iter(records('reach_detail'))
    stats=defaultdict(Counter)
    sens=[];examples=[]; examples_checked=set()
    for lim in records('envelope'):
        c=lim[0]
        i,a,b,total,end,best,judge,wcount,ties,exact,num,states,upper,reachable=map(int,lim[1:])
        les=next(logs);p=next(rc)
        assert (les[0],int(les[2]),int(les[3]))==(c,i,a)
        assert (p[0],int(p[2]),int(p[3]),int(p[4]),int(p[6]),int(int(p[7])>=0))==(c,i,a,b,states,reachable)
        v=tuple(map(int,les[4:]))
        # Forecast each fixed evaluator. A stable point allows an early stop.
        ends=[];two=[]
        base=nxt(a,v)
        for e,r in enumerate(base):
            z=nxt(r,v)[e] if r!=a else r
            two.append(z)
            if z!=r:
                for _ in range(18):
                    r=z
                    z=nxt(r,v)[e]
                    if z==r:break
            ends.append(z)
        assert ends[204]==b and total==SCORE[b]
        winner=max([204,*range(256)],key=lambda e:SCORE[ends[e]])
        assert (winner,ends[winner],SCORE[ends[winner]])==(judge,end,best)
        assert sum(SCORE[x]>total for x in ends)==wcount
        assert sum(SCORE[x]==total for x in ends)==ties
        assert sum(SCORE[x]==total and x==254 for x in ends)==exact and num==len(set(ends))
        max2=max(map(SCORE.__getitem__,two))
        if max2>SCORE[two[204]]:
            eq=[j for j in range(256) if SCORE[two[j]]==max2]
            better=sum(SCORE[ends[j]]>total for j in eq)
            worse=sum(SCORE[ends[j]]<total for j in eq)
            sens.append([c,i,len(eq),min(eq),max(eq),better,worse,len(eq)-better-worse,ends[min(eq)],ends[max(eq)]])
        for h,d,mode in product((1,2,4,20),(1,2,3,8),('carry','reset')):
            row=next(meta)
            assert row[:5]==[c,str(i),str(h),str(d),mode]
            st,ref,final,ev,sw,diff,lower,decline,s,full,match=map(int,row[5:])
            assert (st,ref,s,full,match)==(a,b,SCORE[final],int(GROWS[final]),int(final==254))
            assert sw in (0,1)
            if h==1 or d==1:assert sw==0
            if h==20 and d==8:assert final==end and sw==(best>total)
            if h==2 and d==8:assert sw==(max2>SCORE[two[204]])
            if not sw:
                assert final==b and ev==204 and (diff,lower,decline)==(0,0,0)
            else:
                x=next(event)
                assert x[:5]==row[:5]
                blk,start,old,e,stay,chosen,sv,cv=map(int,x[5:])
                assert blk==0 and start==a and old==204 and cv>sv
                assert ev==(e if mode=='carry' else 204)
                t=trace(a,v,e,h);assert t[-1]==chosen and trace(a,v,204,h)[-1]==stay
                assert (sv,cv)==(SCORE[stay],SCORE[chosen])
                available=[204]+[j for j in range(256) if (204^j).bit_count()<=d]
                key=lambda k:SCORE[trace(a,v,k,h)[-1]]
                assert e==max(available,key=key)
                rest=trace(chosen,v,ev,20-h)
                path=t+rest[1:]
                assert path[-1]==final
                assert sum(q!=nxt(r,v)[204] for r,q in zip(path,path[1:]))==diff
                assert sum(SCORE[q]<SCORE[nxt(r,v)[204]] for r,q in zip(path,path[1:]))==lower
                assert sum(SCORE[q]<SCORE[r] for r,q in zip(path,path[1:]))==decline
                if c=='F' and d==8 and (i in (5,69) or (h,mode,final) not in examples_checked):
                    examples_checked.add((h,mode,final))
                    for j,r in enumerate(path):
                        here=e if j<=h else ev
                        examples.append([c,i,h,mode,j,r,here,SCORE[r],V[here][r],V[128][r],V[142][r]])
            arr=stats[c,h,d,mode]
            arr.update(n=1,switched=int(sw>0),different=int(diff>0),below_best=int(lower>0),
                       reduced=int(decline>0),full=full,exact=match,net_gain=int(s>total),
                       net_loss=int(s<total),end_changed=int(final!=b),sum_score=s)
    assert all(next(z,None) is None for z in (meta,event,logs,rc))
    assert len(stats)==192
    dump('self_summary','condition horizon radius mode '+' '.join(next(iter(stats.values())).keys()),
        [[*k,*r.values()] for k,r in stats.items()])
    dump('judge_order','condition run tied_judges first last better worse same first_end last_end',sens)
    dump('examples','condition run horizon mode generation rule evaluator old_score current_score score128 score142',examples)
    print('OK: forecasts for 24,576 sets with all 256 tables, 786,432 experiment rows and all changes')
    print('Two-generation sensitivity:',Counter((x[0],*x[2:]) for x in sens))
if __name__=='__main__':
    if not __debug__:raise ValueError('assertions required')
    check()
    audit()
