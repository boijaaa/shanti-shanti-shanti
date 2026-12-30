"""Second implementation. Check readouts by constructing Python truth-table strings."""
from assess import P,js,readcsv,cards,csvout
import re
from collections import defaultdict
def main():
    available=readcsv('results/design.csv')
    direct={(r['id'],int(r['rule'])):r['readout'] for r in readcsv('results/direct.csv')}
    check={(r['id'],r['scene'],r['letter']):r for r in readcsv('results/cards.csv')}
    chosen={(r['id'],r['scene'],int(r['rule'])):r['readout'] for r in readcsv('results/chosen.csv')}
    matches=[]
    for z in available:
        tag=z['id']; base=P/'cases'/tag
        q=js(base/'2.json')
        assert len(set(q['flip']))==len(q['flip'])
        lights=set(q['flip'])^{128,129}
        x=''.join('1' if i in lights else '0' for i in range(257))
        shifted=x[-1]+x+x+x[0]
        keys=[shifted[i:i+3] for i in range(q['start'],q['start']+q['length'])]
        if tag=='w05':
            assert len(set((x+x)[i:i+8] for i in range(257)))==256
        elif tag=='w14':
            assert keys==['000','001','010','100']
        else:
            assert re.findall(r'(?<![0-9])[01]{3}(?![0-9])',q['use'])==keys
        for r in range(256):
            table=dict(zip((format(i,'03b') for i in range(7,-1,-1)),format(r,'08b')))
            assert ''.join(table[k] for k in keys)==direct[tag,r]
        for scene,offers in cards(base).items():
            for letter,s in offers.items():
                d=defaultdict(list)
                for r in range(256):
                    table=format(r,'08b')[::-1]
                    out=[table[int(s[j:j+3],2)] for j in range(9)]
                    lines=(out[0::2],out[1::2]) if scene=='I' else (out[:4],out[4:])
                    obs=out[0]+''.join('1' if a!=b else '0' for line in lines for a,b in zip(line,line[1:]))
                    if scene=='I':
                        obs=obs[0]+''.join(obs[i] for i in [1,5,2,6,3,7,4])
                    d[obs].append(r)
                    if check[tag,scene,letter]['chosen']=='1':
                        assert obs==chosen[tag,scene,r]
                assert len(d)==int(check[tag,scene,letter]['n_records'])
                if tag=='w01' and scene=='II' and letter in ('b','d'):
                    for obs,rs in sorted(d.items()):
                        matches.append(dict(card=letter,bits=obs,rules=' '.join(map(str,rs))))
    csvout('example.csv',matches)
    print('Verified',len(direct),'direct observations,',len(check)*256,'candidate observations,',len(chosen),'selected observations.')
if __name__=='__main__':main()
