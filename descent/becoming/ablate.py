"""At the 2.5 billion handoff, remove only the 7680*a accumulated terms."""
from pathlib import Path
from struct import unpack
import sys
from cycle import rules
from verify import recover

def advance(state,r):
    h=state[0]
    q,x=divmod(state[1+h],7680)
    shift,a,y,c,i=r[x]
    d=(q>>(3*(x%12)))&7
    state[h+1]=(state[h+1]+1+7680*a)%(7680<<36)
    state[0]=(h+shift+d)%8
    return h,c,i,y,a,d,state[0]

def run(root,n=1000000):
    if not __debug__: raise SystemExit('Enable assertions')
    r=rules()
    left=list(unpack('<B8Q',(root/'half.bin').read_bytes()))
    depth,counts,hits,uses=recover(r,left[1:])
    assert depth==2_500_000_000
    right=[left[0]]+[j*961+u for j,u in enumerate(uses)]
    assert all((l-r)%7680==0 for l,r in zip(left,right)) and left[0]==right[0]
    assert sum(left)-sum(right)==7680*(counts[1]+2*counts[2])
    names=['which','circuit','input','output','action','digit','next']
    first=[None]*len(names)
    diffs=[0]*len(names)
    same_choice_error=0
    log=[]
    for t in range(1,n+1):
        l=advance(left,r)
        s=advance(right,r)
        if l[1:3]==s[1:3]:
            same_choice_error += int(l[4]!=s[4])
        if t<=16: log.append((t,)+l+s)
        for j,(a,b) in enumerate(zip(l,s)):
            if a!=b:
                if first[j] is None:first[j]=t
                diffs[j]+=1
    assert same_choice_error==0 and diffs[4]>0
    print('steps from handoff:',n)
    for i,key in enumerate(names):
        print(key, 'first difference',first[i], 'different steps',diffs[i])
    print('different actions when circuit and input coincide:',same_choice_error)
    print('step,'+','.join(prefix+key for prefix in ('saved_', 'removed_') for key in names))
    for row in log:
        print(','.join(map(str,row)))
    return log
if __name__=='__main__':run(Path(sys.argv[1]) if len(sys.argv)>1 else Path('results'))
