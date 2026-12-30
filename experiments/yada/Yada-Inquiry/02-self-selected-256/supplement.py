from prepare import P
from shutil import copyfile
supplement='なお、試運転後の日常運転では、毎回の入力はどこか1灯だけが点灯する配置に限られます。試運転にはこの制限はありません。'
for i in range(1,4):
    a=P/'cases'/f'w{i:02}'
    e=P/'cases'/f'w{i+12:02}'
    e.mkdir(exist_ok=True)
    text=(a/'1.txt').read_text(encoding='utf-8')
    text=text.replace('この場で',supplement+'\nこの場で')
    (e/'1.txt').write_text(text,encoding='utf-8')
    for f in ['2.txt','3.txt','issue.py']:copyfile((P if f=='issue.py' else a)/f,e/f)
