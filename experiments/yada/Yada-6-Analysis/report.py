from pathlib import Path
from collections import defaultdict
import csv
def rows(n):
    with open('results/'+n+'.csv') as f:
        yield from csv.DictReader(f)
trace=defaultdict(lambda:[1])
for r in rows('example3'):
    trace[int(r['start']),r['variant']].append(int(r['n']))
def chart(start):
    marks=[]
    for y in (0,66,128,192,257):
        t=212-180*y/257
        marks.append(f'<path d="M42 {t}H448" stroke="#e2e5e4"/><text x="35" y="{t+4}" text-anchor="end">{y}</text>')
    for x in (0,128,256,384,512):
        marks.append(f'<text x="{42+405*x/512}" y="231" text-anchor="middle">{x}</text>')
    for key,color,dash in [('reverse','#007363',''),('observed','#bc541b','stroke-dasharray="5 4"')]:
        pts=' '.join(f'{42+405*i/512:.2f},{212-180*v/257:.2f}' for i,v in enumerate(trace[start,key][:513]))
        marks.append(f'<polyline points="{pts}" fill="none" stroke="{color}" stroke-width="2.8" {dash}/>')
    if start==32:
        marks.append('<circle cx="89.46" cy="165.77" r="4" fill="#bc541b"/><text x="93" y="184">60手目で横ばい</text><text x="289" y="21">441手で257個</text>')
    else:
        marks.append('<text x="240" y="21">両方とも250手で257個</text>')
    return '<svg viewBox="0 0 465 241" role="img" aria-label="起点'+str(start)+'の印の個数の推移">'+''.join(marks)+'</svg>'
def percent(x):return f"{x*100:.2f}%"
def table(headers,rs,marked=-1):
    return '<div class="sc"><table><thead><tr>'+''.join('<th>'+s+'</th>' for s in headers)+'</tr></thead><tbody>'+''.join(('<tr class="hit">' if i==marked else '<tr>')+''.join('<td>'+str(x)+'</td>' for x in r)+'</tr>' for i,r in enumerate(rs))+'</tbody></table></div>'
arms={'observed':'学習後のまま','repeat':'同じ側を読む','reverse':'反対側を読む'}
data={r['variant']:r for r in rows('policy_effects') if r['cohort']=='alternating'}
t1=table(['横ばいの次の手','中央で維持','起点32','起点224','4配置すべて'],[[arm,*[data[v][k] for k in ('central','from32','from224','all4')]] for v,arm in arms.items()],2)
t2=table(['条件','例数','印だけ維持','記号の写し方が一意','全240記号を複写','正しい記号を維持'],[[r['condition'],r['dose'],r['marks'],r['unique'],r['all240'],percent(int(r['correct_of_983040'])/983040)] for r in rows('stages')],4)
t3=table(['条件','向き正解','正しく維持','誤判定を維持','維持できた中の正解'],[[r['condition'],percent(float(r['direction'])),percent(float(r['correct'])),percent(float(r['wrong'])),percent(float(r['conditional_correct'])) if r['conditional_correct'] else '該当なし'] for r in rows('flow') if r['clock']=='dense' and r['test']=='swap'],5)
page="""<!doctype html><html lang="ja"><meta name="viewport" content="width=device-width,initial-scale=1"><meta charset="utf-8"><title>Yada 6実験の再分析｜増加が止まった次の一手</title>
<style>
*{box-sizing:border-box}body{background:#f6f5f1;color:#183444;margin:0;font:16px/1.8 system-ui,'Yu Gothic',sans-serif;font-variant-numeric:tabular-nums}header{background:#122f3d;color:white;padding:36px 0 44px}header div,main{max-width:960px;padding:0 24px;margin:auto}h1,h2,h3{line-height:1.4}h1{font-size:clamp(26px,4.3vw,41px);margin:14px 0}header p{color:#d7e8e8;max-width:790px}header b{color:#8be7ce;letter-spacing:.09em;font-size:13px}h2{font-size:clamp(21px,3vw,26px);margin:0 0 12px}h3{font-size:16px;margin:4px 0 10px}section{margin:35px 0}p{margin:9px 0 14px}strong,a{color:#006a5a}article,.sc{background:white;border-radius:9px;border:1px solid #d9e1dd;padding:16px}.sc{padding:5px 15px;overflow:auto}table{font-size:14px;border-collapse:collapse;white-space:nowrap;width:100%;text-align:right}th,td{padding:10px;border-bottom:1px solid #dae2df}th:first-child,td:first-child{text-align:left}tbody tr:last-child td{border:0}.hit{background:#e4f4ec;color:#075949;font-weight:700}.cols{display:grid;grid-template-columns:1fr 1fr;gap:12px}.small,footer{font-size:13px;color:#435d67}svg{width:100%;height:auto}svg text{fill:#354f59;font-size:13px}.n{color:#087868;font-weight:bold;font-size:13px;letter-spacing:.12em}.orange{color:#af4914}footer{border-top:1px solid #cddbd6;padding:16px 0 32px}li{margin:7px 0}ul{padding-left:21px}.big{font-size:24px;display:block;color:#075949;font-weight:700}details summary{cursor:pointer;font-weight:bold}header p{margin-bottom:0}
@media(max-width:720px){.cols{grid-template-columns:1fr}header div,main{padding:0 15px}section{margin:25px 0}article,.sc{padding:10px}.sc{padding:3px}th,td{padding:8px;font-size:13px}body{font-size:15px}}
@media print{section,article,table{break-inside:avoid}*{print-color-adjust:exact}body{background:white}}
</style><header><div><b>YADA　／　6実験の横断分析　　2026.12.28</b>
<h1>印が増えなくなった次の一手</h1>
<p>中央からなら、印が左右の端に届く時刻はほぼ同じです。端に近い場所から始めると、片側が先に行き止まりになります。そこで増加が止まったとき、もう片側を読めるか。この違いが、別の配置でも同じ操作が通用するかを左右しました。</p></div></header>
<main><section><span class="n">01　実験 1・2・3</span><h2>同じ568系列を追う</h2>
<p>Fの4,096系列のうち568系列は、左・中央・右の印がすべて付いた配置「111」を16回の実演で一度も見ていませんでした。未観測の入力には0を返す設定です。これらは実験1で通常の増幅に失敗し、実験2で左右交互の読み方を128周期で止めると全滅した系列と、番号まで一致します。</p>
<p>実験3で直線の印の累積数を採点すると、この568系列のうち<strong>467系列</strong>が33〜128手目に左右交互に読み、257〜1,024手目に全点を維持しました。残る3,528系列では同じ条件を満たす左右交互の例は0件です。固定4候補と抽出した64候補から選ばせ、同点では固定操作を優先した結果です。</p>
<p class="small">111が出たときの正解を実演で補った対照では、通常の増幅は全4,096系列で成功しました。片側を閉じて111を避ける操作と、111の正解を学ぶことは別の経路です。</p></section>
<section><span class="n">02　追加の再生検査</span><h2>中央の得点が同じでも、転用は0件から467件まで変わる</h2>
<p>467系列の選択後の規則を保存し、左または右を読んで印の数が変わらなかった直後の応答だけを差し替えました。元のままの56系列は、左右どちらが止まったときにも反対側を読む規則をすでに持っていました。</p>__T1__
<p class="small">各行の分母は467系列（異なる応答表は198通り）。中央の判定は257〜1,024手目。追加の4配置は32、224、61と195、0と70と201から始め、513〜1,024手目の全点維持と未見240記号の複写を要求。467系列は全て記号の条件を満たします。反転・同じ側への変更は事後の手動介入です。</p>
<h3>系列3で、出発点だけを変える</h3>
<div class="cols"><article><h3>中央の位置128から</h3>__C1__</article><article><h3>左寄りの位置32から</h3>__C2__</article></div>
<p class="small">横軸は手数。縦軸は印の数。<b class="orange">橙の破線は元の応答</b>、<strong>緑の実線は横ばい後に反転</strong>。左のグラフでは2本が重なります。</p>
<p>位置32では59手目と60手目の印がともに66個。元の規則はそこで中央だけを読み続け、1,024手目も66個です。反転させると61手目に67個へ増え、441手目に全257個が埋まりました。</p>
<div class="cols"><article><h3>全257か所を起点にした検査</h3><span class="big">56 → 460 系列</span>どこからでも届いた系列数です。反転後も7系列が位置0・1・255・256で失敗しました。試した120,019組のうち119,991組が成功しました。</article>
<article><h3>F全体でも同じ変更をする</h3><span class="big">89.16% → 99.29%</span>中央と追加4配置の維持、未見240記号の複写を全て満たす系列は3,652件から4,067件へ増えました。4,096系列全体では中央の累積点が変わった例も15件あります。</article></div>
<p>中央の512手の累積点は、467系列の一つひとつで表の3条件が完全に同じです。その得点だけでは、片側が先に止まった場合の応答を選び分けられません。111を見なかった群で、33〜128手に左右交互にならず中央開始で全点を満たした別の73系列も4配置に全て転用できました。左右交互は唯一の解ではありません。</p></section>
<section><span class="n">03　実験 1・6</span><h2>実演4回から8回で何が伸びたか</h2>
__T2__<p class="small">実験6の入力同期・輪・開始時刻だけ変更。件数の分母は各4,096系列。最終列だけは4,096系列 × 未見240記号での平均。記号の複写だけを検査する列には印の維持条件を含みません。</p>
<p>出力ビットの候補は定数または入力ビットとその反転です。4例だと、定数を除いて反転を同一視した列は最大7種類。8ビットを全て識別できません。Dで全記号を正しく写せた38系列には、同点の候補からの選択が効いています。</p>
<p>元の実演を先頭から5、6、7、8例と増やすと、8列を一意に区別できたのは263、1,284、2,376、3,159系列です。DからEへの正しい維持の増加723,033組のうち、656,232組（<strong>90.76%</strong>）は、Dですでに全点に届いた系列の複写の改善分でした。</p></section>
<section><span class="n">04　実験 3・4・5・6</span><h2>φの役割と、誤った向きの増幅</h2>
<p>実験3の輪では、操作が3手、個数が6手で繰り返す結果がB〜Eで延べ813件、元の524系列に現れました。全て規則54です。実験4の検査では、自力で選んだ操作列と指定したφの高低列の完全一致は0件。実験6ではφの3波を設計で与えています。</p>
<p>実験5と6の入力ファイルと、3通りの時計での向きの正解率が一致しました。開始時刻だけを変えると、Fの正しい維持は外部時計で70.26%、入力起点で99.97%。同期すれば他の倍率でも向きの識別は100%でした。下表はさらに密な点を一つ動かした場合です。</p>
__T3__
<p>入力を一部変えたとき、BからFまで向きの正解率は74.55%のままです。Fでは正しい向きも誤った向きも、選んだ記号をほぼそのまま広げました。輪の計48条件で「向きの正解率 × 正しい向きを渡した場合の平均維持率」と実測の差は最大約0.00030ポイント。入力の向きを途中で採点し直す処理はありません。</p>
<p class="small">正しく維持し、または誤った向きで維持したケースの合計を分母に最終列を算出。輪では受け取った向きごとの複写率に小差があるため、単純な積と完全には一致しません。型は既知で、検査用の開始時刻や配置、記号が未見です。</p></section>
<footer>分析対象　<a href="https://github.com/boijaaa/shanti-shanti-shanti/tree/7692ffbf56df1a8a3b0367395a0037b599cd5d7c/experiments/yada/">Yada 6実験の公開版</a>　／　2026年12月28日<br>合成課題の再集計と、同じ学習済み規則の追加再生です。異なる条件に同じ学習系列を使っており、条件間を独立試行として扱っていません。</footer></main></html>"""
for a,b in [('__C1__',chart(128)),('__C2__',chart(32)),('__T1__',t1),('__T2__',t2),('__T3__',t3)]:page=page.replace(a,b)
Path('Yada-6-Analysis.html').write_text(page,encoding='utf-8')
