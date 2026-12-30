"""Recheck all submitted observation designs. Python 3.10+, no dependencies."""
import csv,json,hashlib
from collections import Counter
from pathlib import Path
from math import comb
from prepare import pairs
P=Path(__file__).resolve().parent
OUT=P/'results'
def js(p):return json.loads(p.read_text(encoding='utf-8'))
def h(data):return hashlib.sha256(data).hexdigest()
def csvout(name,rows):
    with (OUT/name).open('w',encoding='utf8',newline='') as f:
        w=csv.DictWriter(f,list(rows[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
def audit(folder):
    t=0
    for i in range(1,5):
        entry=js(folder/f'log{i}.json')
        assert entry['stage']==i and entry['time_ns']>=t
        t=entry['time_ns']
        if i>1:
            assert h((folder/f'{i-1}.json').read_bytes())==entry['previous_sha256']
        given=(folder/f'{i}.txt').read_bytes() if i<4 else '受付完了'.encode()
        assert h(given)==entry['issued_sha256']
        if i<3:
            for term in ['予測','コスト','費用','最小化','単射','オイラー','一意','識別','網羅','区別','256規則']:
                assert term not in given.decode()
def keys(x):
    return [4*x[i-1]+2*x[i]+x[(i+1)%len(x)] for i in range(len(x))]
def outcome(r,K):return ''.join(str((r>>k)&1) for k in K)
def stats(c):
    cnt=Counter(c)
    return len(cnt),max(cnt.values()),sum(comb(n,2) for n in cnt.values())
def design(tag,z):
    if not z['run']:return [],['']*256
    L=z['length'];s=z['start'];flip=z['flip']
    if not (1<=L<=257 and 0<=s<257 and all(0<=i<257 for i in flip)):
        return [],['']*256
    state=[int(i in {128,129}) for i in range(257)]
    for i in flip:state[i]^=1
    k=keys(state)
    local=(k+k)[s:s+L]
    readings=[]
    for r in range(256):
        observed=outcome(r,local)
        assert observed==(outcome(r,k)*2)[s:s+L]
        readings.append(observed)
    assert stats(readings)[0]==2**len(set(local))
    return local,readings
def cards(folder):
    lines=(folder/'3.txt').read_text(encoding='utf8').splitlines()
    result={}
    for scene in ('I','II'):
        i=lines.index('場面'+scene+'　ペア '+str(pairs(scene)))
        result[scene]=dict(line.split() for line in lines[i+1:i+5])
    return result
def diagnostic(s,scene):
    local=keys(list(map(int,s)))[1:10]
    assert len(set(local))==8 and len(local)==9
    dupe=[i for i,k in enumerate(local) if local.count(k)==2]
    connected={local[0]}
    for _ in range(8):
        for i,j in pairs(scene):
            if local[i] in connected or local[j] in connected:
                connected.update((local[i],local[j]))
    records=[]
    for rule in range(256):
        y=outcome(rule,local)
        records.append(y[0]+''.join(str(int(y[i]!=y[j])) for i,j in pairs(scene)))
    assert stats(records)[0]==(256 if len(connected)==8 else 128)
    return dupe,records
def retained(records,targets):
    table={}
    for i,read in enumerate(records):
        t=outcome(i,targets)
        if table.setdefault(read,t)!=t:return 0
    return 1
def readcsv(file):return list(csv.DictReader((P/file).read_text(encoding='utf-8').splitlines()))
def main():
    OUT.mkdir(exist_ok=True)
    cod=readcsv('coding.csv')+readcsv('extra.csv')
    other=dict(zip((P/'order.txt').read_text().split(),js(P/'second.json')['labels']))
    rows=[]; selections=[]; logs=[]; picks=[]
    for index,classification in enumerate(cod):
        tag=classification['id']; g='ABCDE'[index//3]
        folder=P/'cases'/tag
        audit(folder)
        z=js(folder/'2.json'); y=js(folder/'3.json')
        k,r=design(tag,z)
        m,b,c=stats(r)
        assert m==2**len(set(k))
        # The archived textual decoding order is checked separately.
        row=dict(id=tag,group=g,label=classification['label'],second=other.get(tag,''),flip_count=len(z['flip']),
                 start=z['start'],length=z['length'],n_patterns=len(set(k)),distinct=m,
                 max_candidates=b,colliding_pairs=c,J=int(m==256),single=retained(r,[0,1,2,4]))
        for rr,sig in enumerate(r):
            logs.append(dict(id=tag,rule=rr,readout=sig))
        for sc,cs in cards(folder).items():
            possible=[]
            for letter,st in cs.items():
                dup,rs=diagnostic(st,sc)
                n,maxc,coll=stats(rs)
                sel=int(y[sc]==letter)
                selections.append(dict(id=tag,scene=sc,letter=letter,input_bits=st,repeated_at=' '.join(map(str,dup)),
                       n_records=n,max_candidates=maxc,colliding_pairs=coll,single=retained(rs,[0,1,2,4]),chosen=sel))
                possible.append(n)
                if sel:
                    row[sc]=letter
                    row[sc+'_records']=n
                    row[sc+'_single']=retained(rs,[0,1,2,4])
                    for rr,sig in enumerate(rs):picks.append(dict(id=tag,scene=sc,rule=rr,readout=sig))
            if sc not in row:row[sc]='-';row[sc+'_records']=row[sc+'_single']=0
            assert sorted(possible)==[128,128,128,256]
        row['T']=int(row['I_records']==row['II_records']==256)
        rows.append(row)
    csvout('design.csv',rows)
    csvout('direct.csv',logs)
    csvout('cards.csv',selections)
    csvout('chosen.csv',picks)
    totals={}
    for idx in ['A','B','C','D','ABCD','E']:
        q=[row for row in rows if row['group'] in idx]
        totals[idx]={'n':len(q),'S':sum(v['label']=='S' for v in q),'F':sum(v['label']=='F' for v in q),
                     'P':sum(v['label']=='P' for v in q),'J':sum(v['J'] for v in q),'T':sum(v['T'] for v in q),
                     'SJ':sum(v['J'] for v in q if v['label']=='S'),'SFTJ':sum(v['J']*v['T'] for v in q if v['label'] in ('S','F')),
                     'STJ':sum(v['J']*v['T'] for v in q if v['label']=='S'),
                     'SFJ':sum(v['J'] for v in q if v['label'] in ('S','F')),
                     'single_direct':sum(v['single'] for v in q),'single_both':sum(v['I_single']*v['II_single'] for v in q)}
        print(idx,totals[idx])
    assert len(other)==12 and len(rows)==15
    totals['agreement']=sum(row['label']==row['second'] for row in rows[:12])
    (OUT/'summary.json').write_text(json.dumps(totals,indent=2)+'\n',encoding='utf-8',newline='\n')
if __name__=='__main__': main()
