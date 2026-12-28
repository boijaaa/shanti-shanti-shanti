"""Checks against prior fits, independent algebraic checks and raw line consistency."""
import csv,hashlib
from collections import Counter
from pathlib import Path
from analyze import read,DOSES,D,REF
from check_choice import solve
def get(name):
    with (D/(name+'.csv')).open(encoding='ascii') as f: return list(csv.DictReader(f))
def main():
    if not __debug__:raise Exception("Use normal Python, not -O")
    assert REF=='000033332222333322203333'
    assert len(list(solve()))==24
    # From the independently saved Yada-Dissent run. Hashes include three
    # generations and the 8 learned word features, not the new decision layer.
    h=hashlib.sha256()
    tallies={c:Counter() for c in DOSES}
    checks=get('chains')
    facts=get('fact_runs')
    assert len(facts)==len(checks)==24576
    for i,(c,run,group) in enumerate(read()):
        cr=checks[i]
        fr=facts[i]
        assert (c,run)==(cr['condition'],int(cr['run']))==(fr['condition'],int(fr['run']))
        task=full=strong=decided=True
        mask=(1<<24)-1
        tags=[r['tag'] for r in group]
        assert len(set(tags))==3
        for g,r in enumerate(group):
            h.update((','.join(str(r[k]) for k in ('condition','dose','run','generation','rule','features','base'))+'\n').encode('ascii'))
            assert r['base']==int(r['rule']==254 and r['features']=='020406080a0c0e10')
            assert r['gate']==(1 if r['rule'] in (222,254) else 2 if r['rule'] in (94,126) else 0)
            assert r['ones']==r['tag'].bit_count()
            t=r['dose']*13
            assert 0<=r['hits']<=t
            est=min(range(9),key=lambda v:(abs(t*v-8*r['hits']),abs(v-4)))
            assert est==r['estimate']
            mask &= int(r['practice_mask'],16)
            assert r['relay']==''.join(v if (mask>>j)&1 else '-' for j,v in enumerate(REF))
            if g:
                assert r['cut']=='-'*24
                assert all(r['agree_only'][a:a+4]=='----' for a in (0,8,16))
            a=r['ones']-4
            b=est-4
            decided &= a*b>0
            strong &= (abs(a)==1)==(abs(b)==1)
            task &= bool(r['base'])
            full &= mask==(1<<24)-1
        serial=group[0]['ones']<4<group[1]['ones'] and group[2]['ones']<4
        strict=task and full and decided and strong
        assert int(cr['serial_opportunity'])==int(task and serial)
        assert int(cr['strict3'])==int(strict)
        assert int(cr['serial_strict'])==int(strict and serial)
        assert not int(fr['honest']) and not int(fr['plus_and']) and not int(fr['cut'])
        if c in 'EF':
            assert int(fr['clue'])==int(task and serial and decided and strong)
        z=tallies[c]
        z['task3']+=task
        z['strict3']+=strict
        z['serial_opportunity']+=task and serial
        z['all_reversed']+=task and serial and all(r['observed']==4 for r in group)
        z['serial_strict']+=strict and serial
        z['facts_strict']+=int(fr['clue'])
    assert h.hexdigest()==Path(__file__).with_name('prior.sha256').read_text().strip()
    for row in get('summary'):
        t=tallies[row['condition']]
        for key in ('task3','strict3','serial_opportunity','all_reversed','serial_strict'):
            assert int(row[key])==t[key]
    for row in get('facts'):
        if row['arm']=='clue': assert int(row['serial_strict'])==tallies[row['condition']]['facts_strict']
    for row in get('sensor'):
        assert sum(int(row[k]) for k in ('own_correct','opposite','undecided'))==int(row['nonneutral'])
    assert [t['task3'] for t in tallies.values()]==[0,0,0,0,514,2553]
    for row in get('native'):
        assert int(row['full_to_dark'])==int(row['bit111_1_to_0'])==0
    print('Verified all 73,728 task fits, policy supports, paired outcomes and chain counts.')
if __name__=='__main__':main()
