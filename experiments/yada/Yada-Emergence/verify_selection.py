"""Recheck all selection records, and compare the fit export with a previous run when supplied."""
from diagnose import read, write
from collections import Counter,defaultdict
from pathlib import Path
import csv,sys
if not __debug__:raise SystemExit("Use Python without -O.")
def main():
    bank=defaultdict(dict)
    for row in read('bank'):
        bank[row['world'],int(row['rule'])][int(row['id'])]=tuple(int(row[k]) for k in ('sum512','peak512','late256'))
    codes=[r['policy'] for r in read('policies')]
    draws=[tuple(map(int,r['draws_in_order'].split())) for r in read('draws')]
    assert len(codes)==8196 and len(draws)==4096 and len(bank)==22
    assert all(len(ids)==len(set(ids))==64 and min(ids)>=4 and max(ids)<8196 for ids in draws)
    previous={}
    if len(sys.argv)>1:
        with Path(sys.argv[1]).open() as f:
            previous={(r['condition'],int(r['run'])):(int(r['rule']),int(r['words_ok'])==240)
                      for r in csv.DictReader(f) if r['mode']=='varied'}
        assert len(previous)==24576
    old=None;total=0;methods=set();base=Counter(); distinct=defaultdict(set);results=defaultdict(Counter)
    seen=set()
    for row in read('selected'):
        w,c,i,r,m=row['world'],row['condition'],int(row['run']),int(row['rule']),row['method']
        if previous:assert previous[c,i]==(r,bool(int(row['words'])))
        key=w,c,i,r
        if key!=old:
            if old is not None:assert set(ids)==methods
            assert (w,c,i) not in seen
            seen.add((w,c,i));old=key;methods=set()
            v=bank[w,r]
            fix=(0,1,2,3)
            all_ids=fix+draws[i]
            pick=lambda choices,j:max(choices,key=lambda x:v[x][j])
            ids={'original':0,'fixed':pick(fix,0),'random':draws[i][0],'peak':pick(all_ids,1),
                 'sum':pick(all_ids,0),'sum_no_priority':pick(draws[i]+fix,0),'late_only':pick(all_ids,2)}
        assert m not in methods
        methods.add(m)
        assert ids[m]==int(row['id']) and codes[ids[m]]==row['policy']
        assert v[ids[m]][:2]==(int(row['sum512']),int(row['peak512']))
        if w=='ring' and r==54:
            d=results[m]
            p=row['policy']
            pair=row['late']=='3' and row['nlate']=='6'
            feedback=(p[2],p[10],p[12])==('3','3','0')
            d.update(n=1,a3_n6=pair,feedback_and_36=feedback and pair,score=int(row['sum512']))
            if m=='sum':
                distinct['eligible'].add(i)
                if pair:
                    assert feedback
                    distinct['win'].add(i);distinct['policies'].add(p)
        total+=1
    assert total==344064 and set(ids)==methods and len(seen)==49152
    print(total,"selections verified", {k:len(v) for k,v in distinct.items()})
    if previous:print('All previous 24,576 prefix fits verified.')
    write("rule54","method n a3_n6 feedback_and_36 score_sum512",([m,*d.values()] for m,d in results.items()))
if __name__=='__main__':main()
