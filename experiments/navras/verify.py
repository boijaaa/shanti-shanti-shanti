"""Check case files, measured traces, independent summary and single-bit interventions."""
import csv
from collections import Counter
from navras import OUT,DOSES,MASK,CENTER,sweeps,ring

def rows(name):
    with (OUT/(name+'.csv')).open(encoding='utf8') as f:
        for rec in csv.DictReader(f):
            yield {k:(int(v) if k not in ('condition','branch','h','internal','ring_hex','classification') else v) for k,v in rec.items()}

def main():
    summary={r['condition']:r for r in rows('summary')}
    cases={(r['condition'],r['run']):r for r in rows('runs')}
    assert len(cases)==24576
    follow={(r['condition'],r['run']):r for r in rows('followup_runs')}
    assert set(follow)=={k for k,v in cases.items() if v['raw_first']>1}
    with (OUT/'independent.txt').open(encoding='utf8') as f:
        lines=f.read().splitlines()
    independently={r['condition']:r for r in csv.DictReader(lines[:-1])}
    assert set(independently)==set(DOSES)
    for a,dose in DOSES.items():
        group=[cases[a,i] for i in range(4096)]
        s=summary[a]
        comp=independently[a]
        assert {v['dose'] for v in group}=={dose}
        assert all(v['fixed0'] and not (v['fixed_peak'] or v['off_peak'] or v['no_light_peak']) for v in group)
        for v in group:
            assert sweeps(v['net'])[v['settled']]==v['settled']
            assert ring(0,v['rule'])==0
            assert v['raw_fixed0']==int(v['sweeps2']==0)
        delayed=[v for v in group if v['raw_first']>1]
        assert len(delayed)==s['delayed']==int(comp['first_after_1'])
        assert sum(v['raw_peak']>=129 for v in delayed)==s['delayed_peak_129']
        assert sum(v['raw_late_full'] for v in delayed)==s['delayed_held']==int(comp['late_full_257_512'])
        assert sum(v['raw_fixed0'] for v in group)==s['raw_fixed']==int(comp['already_fixed'])
        assert sum(not v['raw_out1'] for v in group)==s['quiet01']==int(comp['zero_t1'])
        assert s['immediate']==int(comp['first_at_1']) and s['latest']==int(comp['latest_t'])
        assert sum(v['seeded_strict'] for v in group)==s['seeded_strict']
        assert sum(v['policy_period']>1 for v in group)==s['policy_cycle']
        assert int(comp['settled_n'])==s['fixed'] and int(comp['settled_started'])==s['fixed_started']==0
    for f in rows('followup'):
        a=f['condition']
        g=[row for (k,_),row in follow.items() if k==a]
        assert f['n']==len(g)==summary[a]['delayed']
        assert f['at_last']==sum(r['onset']==r['internal_settled_at'] for r in g)
        assert f['veto_last_start']==sum(r['veto_last_first']>0 for r in g)
        assert f['at_last']+f['veto_last_start']==f['n']
        assert f['held111off']==0 and f['held111on']==sum(r['held111on'] for r in g)
        if a=='F':assert f['held111on']==f['n']==363
    # Recompute selected trajectories with literal lists, updating all sites.
    groups={}
    for row in rows('example'):
        groups.setdefault(row['branch'],[]).append(row)
    assert set(groups)=={'visible','fixed','seeded','cut'}
    for group,seq in groups.items():
        r=cases['F',seq[0]['run']]['rule']
        x=[0]*257
        if group=='seeded':x[128]=1
        assert len(seq)==513
        for t,rec in enumerate(seq):
            if t:
                delta=(int(seq[t-1]['h'],2)^int(rec['h'],2))&1
                if group=='cut':delta=0
                assert delta==rec['pulse']
                x=[(r>>(4*x[i-1]+2*x[i]+x[(i+1)%257]))&1 for i in range(257)]
                x[128]|=delta
            assert t==rec['t'] and sum(x)==rec['marks'] and sum(a<<i for i,a in enumerate(x))==int(rec['ring_hex'],16)
    pair=list(rows('pair'))
    assert len(pair)==1026
    p,q=pair[:513],pair[513:]
    assert p[0]['rule']^q[0]['rule']==128
    assert all((u['t'],u['internal'],u['pulse'])==(v['t'],v['internal'],v['pulse']) for u,v in zip(p,q))
    assert [v['marks'] for v in q]==[v['marks'] for v in groups['visible']]
    assert [v['marks'] for v in q[:7]]==[0,0,0,0,1,3,5]
    assert q[132]['marks']==257 and p[132]['marks']==4
    assert Counter(x['classification'] for x in rows('all_rules'))=={'fixed_blank':128,'jump_full':64,'alternating':64}
    assert sum(r['fixed'] for r in rows('small_ring'))==3400 and not any(r['left_fixed'] for r in rows('small_ring'))
    print('PASS: 24,576 paired rows, independent totals,',len(follow),'delayed rows, recorded traces, 256 rules and 9-site census.')

if __name__=='__main__': main()
