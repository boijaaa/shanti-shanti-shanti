"""Native Yada reception and ablation tests. Python 3.11+, no packages.
Only input is native_weights.csv in this directory, the frequencies of learned
rules in the varied arm of the original Yada series.
"""
import csv
from pathlib import Path

HERE=Path(__file__).resolve().parent
N=257
S=N//2
HOPS=8


def update(m,p,rules,mutual,dead=(),ring=True):
    """Apply all decisions together. A removed site stays absent as sender and receiver."""
    active=[True]*N
    for i in dead:
        assert m[i]==0
        active[i]=False
    ctx=[0]*N
    for i in range(N):
        if active[i]:
            a=(m[i-1] & (p[i-1]>>1)) if i or ring else 0
            b=(m[(i+1)%N] & p[(i+1)%N]) if i+1<N or ring else 0
            ctx[i]=4*a+2*m[i]+b
    q=p[:]
    if mutual:
        for i in range(N):
            if not m[i]:
                continue
            for j,flip,mask in ((i-1,1,1),(i+1,4,2)):
                if not ring and not 0<=j<N:
                    continue
                j%=N
                if active[j]:
                    # A target interprets its own three-bit window. In the native
                    # homogeneous setup the same rule is used at every position.
                    y=(rules[j]>>ctx[j])&1
                    alt=(rules[j]>>(ctx[j]^flip))&1
                    if alt>y:
                        q[i]^=mask
    z=[0]*N
    for j in range(N):
        if active[j]:
            a=(m[j-1] & (q[j-1]>>1)) if j or ring else 0
            b=(m[(j+1)%N] & q[(j+1)%N]) if j+1<N or ring else 0
            z[j]=(rules[j]>>(4*a+2*m[j]+b))&1
    return z,q


def isolated(m0,p0,rule,mutual,mode):
    """Test the next eight clockwise transfers. After every decision the previous
    sender is removed. Only a target's own mark and policy survive the cut."""
    m=[0]*N
    p=[3]*N
    m[S]=m0
    p[S]=p0
    rules=[rule]*N
    reached=0
    dead=set()
    for i in range(S,S+HOPS):
        if mode=='erase_sender':
            rules[i]=0
        if mode=='blank_targets':
            rules[i+1:]=[0]*(N-i-1)
        assert not any(m[:i]) and not any(m[i+1:])
        z,q=update(m,p,rules,mutual,dead,ring=False)
        # Replay the same transition with the only active state removed.
        zr,_=update([0]*N,p,rules,mutual,dead,ring=False)
        if z[i+1]==0 or zr[i+1]!=0:
            break
        reached+=1
        # This recipient was silent before reception. It acquired no new policy.
        assert q[i+1]==p[i+1]==3
        dead.add(i)
        m=[0]*N
        m[i+1]=z[i+1]
        p=q
    return reached


def single(rule,mutual):
    m=[0]*N
    m[S]=1
    p=[3]*N
    rules=[rule]*N
    z,q=update(m,p,rules,mutual)
    received=z[S+1]
    assert received==((rule>>4)&1)
    assert q[S+1]==3
    zero_dest=rules[:]
    zero_dest[S+1]=0
    z0,_=update(m,p,zero_dest,mutual)
    assert z0[S+1]==0
    original=isolated(received,q[S+1],rule,mutual,'original')
    direct=isolated(1,3,rule,mutual,'original')
    erased=isolated(received,q[S+1],rule,mutual,'erase_sender')
    blank=isolated(received,q[S+1],rule,mutual,'blank_targets')
    missing=isolated(0,q[S+1],rule,mutual,'original')
    # Unmodified ring after the first transfer, with the original source
    # permanently removed and BOTH first recipients still attached.
    z[S]=0
    q[S]=0
    touched=z[:]
    post=[]
    for _ in range(256):
        z,q=update(z,q,rules,mutual,{S})
        assert z[S]==0
        post.append(sum(z))
        touched=[i|j for i,j in zip(touched,z)]
    assert original==direct==erased and not blank and not missing
    assert original in (0,HOPS)
    return dict(received=received,initial_blank_receiver=z0[S+1],active_hops=original,
                direct_hops=direct,erased_sender_hops=erased,blank_target_hops=blank,
                no_mark_hops=missing,detached_ever=sum(touched),
                detached_final=post[-1],detached_min_last64=min(post[-64:]))


def save(name,records):
    with (HERE/name).open('w',newline='',encoding='utf-8') as f:
        out=csv.DictWriter(f,fieldnames=records[0].keys(),lineterminator='\n')
        out.writeheader()
        out.writerows(records)


def main():
    assert __debug__
    with (HERE/'native_weights.csv').open(encoding='utf-8') as f:
        weights={int(x['rule']):{c:int(x[c]) for c in 'ABCDEF'} for x in csv.DictReader(f)}
    assert len(weights)==11 and all(not r&1 for r in weights)
    detail=[]
    rows=[]
    for mode in ['original','mutual']:
        result={r:single(r,mode=='mutual') for r in weights}
        detail.extend(dict(mode=mode,rule=r,**v) for r,v in result.items())
        for c,k in zip('ABCDEF',[0,1,2,4,8,16]):
            def total(key,threshold):
                return sum(weights[r][c] for r,x in result.items() if x[key]>=threshold)
            n=sum(x[c] for x in weights.values())
            assert n==4096
            rows.append(dict(mode=mode,condition=c,dose=k,n=n,
                received=total('received',1),received_if_blank=total('initial_blank_receiver',1),
                next_recipient=total('active_hops',1),relay8=total('active_hops',HOPS),
                direct8=total('direct_hops',HOPS),erased_sender8=total('erased_sender_hops',HOPS),
                blank_target8=total('blank_target_hops',HOPS),no_mark8=total('no_mark_hops',HOPS),
                ring_all_ever=total('detached_ever',N-1),ring_any_final=total('detached_final',1),
                ring_all_final=total('detached_final',N-1),ring_all_last64=total('detached_min_last64',N-1)))
    save('native_by_rule.csv',detail)
    save('native_summary.csv',rows)
    print('PASS native relay and original-source deletion in both modes, 11 rules, A-F.')


if __name__=='__main__':
    main()
