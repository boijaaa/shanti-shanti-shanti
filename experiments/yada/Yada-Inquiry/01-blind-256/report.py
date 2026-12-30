from pathlib import Path
from html import escape
import json,csv
P=Path(__file__).resolve().parent
def read(p): return (P/p).read_text(encoding='utf8')
rows=list(csv.DictReader(read('results/by_trial.csv').splitlines()))
def appendix(g,idx):
    title=['仕組みのみ','旧機の記録のみ','仕組みと旧機の記録','本番で1灯だけ点灯','右の参照位置を変更'][idx]
    part=f'<details><summary>{g}　{title}</summary><h3>課題文</h3><pre>{escape(read(g+".txt"))}</pre>'
    for row in rows[3*idx:3*idx+3]:
        r=json.loads(read('records/'+row['id']+'.json'))
        part+='<h3>'+row['id']+'　反転 '+row['flip'].replace(' ','・')+'　開始 '+row['start']+'　長さ '+row['length']+'</h3>'
        part+='<p>'+escape(r['predict'])+'</p><p>'+escape(r['basis'])+'</p>'
    return part+'</details>'
html=read('template.html').replace('<!--DATA-->',''.join(appendix(g,i) for i,g in enumerate('ABCDE')))
(P/'Blind-256.html').write_text(html,encoding='utf8',newline='\n')
