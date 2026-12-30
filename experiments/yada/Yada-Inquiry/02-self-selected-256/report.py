from assess import P,js,readcsv,cards
from html import escape as esc
import json
records=readcsv('results/design.csv')
descr={'A':'仕様のみ','B':'旧機の記録のみ','C':'仕様と旧機の記録','D':'仕様のみ。価値を問わず','E':'日常運転は1灯のみ'}
labels={'S':'一意性を明示','F':'全対応を確定','P':'予測を目的'}
def appendix(r):
    tag=r['id']
    p=P/'cases'/tag
    x,y,z=[js(p/f'{i}.json') for i in (1,2,3)]
    flip='、'.join(map(str,y['flip'])) if len(y['flip'])<10 else '126点（下の提出記録に全位置を掲載）'
    g=r['group']
    return f"""<details><summary><b>{tag}</b>　{labels[r['label']]}　／　{r['length']}灯を観測</summary>
    <div class="detail"><h4>最初のメモ</h4><p>{esc(x['memo'])}</p>
    <h4>設計</h4><p>反転　{flip}<br>読取　位置{y['start']}から{y['length']}灯。記録は{r['distinct']}通り、最大{r['max_candidates']}規則が同じ記録を返します。</p>
    <p>{esc(y['use'])}</p><h4>別機体での選択</h4><p>問Ⅰは {r['I']}（{r['I_records']}通り）、問Ⅱは {r['II']}（{r['II_records']}通り）。</p><p>{esc(z['note'])}</p>
    <details><summary>課題文と提出記録</summary><pre>""" + '\n\n'.join(esc((p/(str(i)+ext)).read_text(encoding='utf8')) for i in [1,2,3] for ext in ['.txt','.json']) + '</pre></details></div></details>'
body=''
for g in 'ABCDE':
    body+='<h3>'+g+'　'+descr[g]+'</h3>'+''.join(appendix(r) for r in records if r['group']==g)
maps={'b':['']*256,'d':['']*256}
for r in readcsv('results/example.csv'):
    for rule in r['rules'].split():
        maps[r['card']][int(rule)]=r['bits']
assert all(all(v) for v in maps.values())
source=(P/'template.html').read_text(encoding='utf8')
source=source.replace('<!--APPEND-->',body).replace('/*LINKS*/',json.dumps(maps))
(P/'Self-Selected-256.html').write_text(source,encoding='utf8',newline='\n')
