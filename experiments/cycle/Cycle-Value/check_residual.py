"""Independently recompute the final-stimulus test and all its passing interventions."""
from verify import rows, evaluate, name, signs, flip, BONDS, save
from collections import Counter,defaultdict
from independent import top
def main():
    if not __debug__:raise ValueError('Run without -O')
    records=iter(rows('residual_runs'))
    n=0
    counts=defaultdict(Counter);out=[]
    for mat in rows('matrices'):
        if mat['arm']=='balanced':continue
        base=[int(mat[f'k{i}{j}']) for i,j in BONDS]
        for arm in ('all','before'):
            r=next(records)
            assert all(r[k]==mat[k] for k in ('condition','dose','run','arm')) and r['training']==arm
            a=tuple({'.':0,'+':1,'-':-1}[s] for s in r['pulse'])
            assert sum(abs(x) for x in a)==int(r['n_active'])<=3
            k=base if arm=='all' else [v-a[i]*a[j] for (i,j),v in zip(BONDS,base)]
            path,settle=evaluate(k)
            b=settle(a)
            assert (b is not None)==bool(int(r['fixed']))
            assert ('******' if b is None else signs(b))==r['end']
            assert (name(b) if b is not None else '')==r['order']
            n+=1
            if b is None:continue
            champion=top(b)
            assert r['top']==('PQRS'[champion] if champion is not None else '-')
            if not r['order']:continue
            z=counts[(r['condition'],r['arm'],arm)]
            z['rank']+=1
            omit=all(settle(a,j)==b for j in range(6))
            repair=all(settle(flip(b,j))==b for j in range(6))
            assert [int(r[p]) for p in ('omit','repaired','both')]==[omit,repair,omit and repair]
            z['both']+=omit and repair
            z['omit']+=omit
            z['repaired']+=repair
            if arm=='all' and r['arm']=='linked' and omit and repair:
                for i,state in enumerate(list(path(a))[:-1]):
                    out.append(dict(condition=r['condition'],run=r['run'],step=i,state=signs(state),order=name(state)))
    assert not next(records,None) and n==147456
    for r in rows('residual'):
        z=counts[r['condition'],r['arm'],r['training']]
        for key in ('rank','both','omit','repaired'): assert z[key]==int(r[key])
    save('residual_trace',out)
    print('Independent verification of',n,'residual trajectories and rank tests passed.')
if __name__=='__main__':main()
