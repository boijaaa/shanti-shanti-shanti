from pathlib import Path
import json, random
P=Path(__file__).resolve().parent
order=sorted((P/'cases').glob('w*'))[:12]
random.Random(443).shuffle(order)
rows=[str(i+1)+' '+json.loads((f/'1.json').read_text(encoding='utf8'))['memo'] for i,f in enumerate(order)]
(P/'memos.txt').write_text('\n'.join(rows)+'\n',encoding='utf8')
(P/'order.txt').write_text(' '.join(f.name for f in order)+'\n',encoding='utf8')
