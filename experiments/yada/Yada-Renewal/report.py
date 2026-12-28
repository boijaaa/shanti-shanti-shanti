from aggregate import rows, Path
import json
summary=[x for x in rows('summary') if x['horizon']=='4096']
data=[[int(x[k]) for k in ('rule','t','lag','site','need','left_after','right_after','marks_after','deciding_sites')]+[x['fork']] for x in rows('examples')]
lag=[[int(x[k]) for k in ('max_lag','cycle','helps_cycle','fresh_cycle','fresh_helps_cycle')]+[x['condition']] for x in rows('delayed')]
def num(n):return f'{int(n):,}'
def line(x):
    c=x['condition']
    n=next(r[2] for r in lag if r[-1]==c and r[0]==4)
    return f"""<tr><th>{c} <small>{x['dose']}回</small></th><td>{num(x['ever'])}</td>
    <td>{num(x['tail_every'])}</td><td>{num(x['tail_chain'])}</td>
    <td class="accent">{num(n)}</td><td>{num(x['tail_full_and_quiet'])}</td></tr>"""
out='''<!doctype html>
<html lang="ja"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>自分の変更が、次の変更を呼ぶか ｜ Yada</title>
<style>
*{box-sizing:border-box}body{margin:0;color:#172d37;background:#f4f5ef;font:16px/1.8 system-ui,"Yu Gothic",sans-serif;font-variant-numeric:tabular-nums}main,header>div,footer{max-width:1000px;margin:auto;padding:0 26px}
header{background:#102f3d;color:#fbfcf8;padding:28px 0 42px;border-top:6px solid #6cd4bb}
.meta{display:flex;justify-content:space-between;gap:10px;flex-wrap:wrap;color:#97dccd;font-size:12px;font-weight:650;letter-spacing:.13em}
h1,h2,h3,p{margin:0}h1{font-size:clamp(26px,4.2vw,42px);line-height:1.4;letter-spacing:.01em;margin:24px 0 15px}header p{max-width:820px;color:#e2eee9;font-size:16px}
section{margin:30px 0}h2{font-size:clamp(21px,2.6vw,27px);line-height:1.45;margin-bottom:12px}h3{font-size:17px;margin-bottom:4px}
p+p{margin-top:10px}.quiet,small,figcaption{color:#53676f;font-size:13px}small{font-weight:400;margin-left:.4em}
.box{background:#fff;border:1px solid #dbe4e0;border-radius:16px;padding:23px;margin-top:14px}.grid{display:grid;grid-template-columns:1fr 1fr;gap:15px}
.accent{color:#006c60;font-weight:750}.ochre{color:#99421a;font-weight:750}.kicker{font-size:12px;font-weight:680;color:#006c60;letter-spacing:.08em;margin-bottom:5px}
.scroll{overflow-x:auto}table{font-size:14px;width:100%;border-collapse:collapse;text-align:right;white-space:nowrap}th,td{padding:9px 10px;border-bottom:1px solid #dfe7e3}
th:first-child{text-align:left}thead th{font-size:13px;line-height:1.6;background:#ebf1ee;color:#36505a}
tr:last-child td,tr:last-child th{border:0}.box>.quiet{margin-top:12px}
.controls{display:flex;gap:10px;flex-wrap:wrap;align-items:center;margin-bottom:16px}button,select{font:inherit;font-size:14px;font-weight:650;color:#204653;background:white;border:1px solid #9db2ae;border-radius:8px;padding:8px 12px;cursor:pointer;max-width:100%}
button[aria-pressed=true]{background:#0d6a61;color:white;border-color:#0d6a61}input{accent-color:#0d6a61}label{font-size:14px}.ruler{display:flex;gap:13px;align-items:center;margin:14px 0 4px;flex-wrap:wrap}.ruler input{min-width:110px;flex:1}
.num{font-size:24px;font-weight:750;color:#006c60}.chip{font-size:13px;padding:5px 10px;border-radius:6px;background:#ecf2f0}
#chart{display:block;width:100%;height:auto}figure{margin:0}.note{border-left:4px solid #0a796c;padding-left:13px;font-size:15px;margin-top:15px}
details{margin:15px 0}summary{cursor:pointer;font-weight:700}details p{margin:12px 0;font-size:14px}footer{font-size:13px;padding-bottom:40px;color:#53676f}a{color:#00685d}
@media(max-width:600px){main,header>div,footer{padding-left:15px;padding-right:15px}.grid{grid-template-columns:1fr;gap:0}.box{padding:14px}td,th{padding:8px 7px}header{padding:19px 0 25px}body{font-size:15px}button{font-size:13px}h1{font-size:26px}section{margin:24px 0}.controls{gap:6px}.scroll th:first-child{position:sticky;left:0;background:#f5f8f7}}
@media print{body{background:white}header{background:white;color:#163642}header p,.meta{color:#163642}.box,table,figure{break-inside:avoid}.scroll{overflow:visible}button,select{display:none}}
</style></head>
<body><header><div><div class="meta"><span>YADA　/　自省と利他</span><span>2026.12.28　 ・ 　A–F</span></div>
<h1>自分の変更が、次の変更を呼ぶか</h1>
<p>相手に印を届けたことが、4手後に自分の方針を再び変える理由になりました。該当したのはBの10系列とCの1系列です。いずれも同じ規則122を学び、同じ4状態を巡りました。</p>
</div></header><main>
<section><div class="kicker">主試験と追加解析　 / 　各条件 4,096 系列</div><h2>更新が続いたとき、誰かの役に立ったか</h2>
<p>257地点を輪に並べ、中央に印を一つ置いて入力を切りました。各地点は自分の送り方だけを変えれば隣の印が増えるかを判断し、一斉に反映します。次の判断には隣で実際に起きた変化を使います。</p>
<div class="box"><div class="scroll"><table><thead><tr><th>条件・実演</th><th>一度でも<br>変更</th><th>末尾で<br>毎手変更</th><th>次の手へ<br>続く鎖</th><th class="accent">便益を伴う鎖<br>4手以内</th><th>全点維持<br>変更停止</th></tr></thead><tbody>@@MAIN@@</tbody></table></div>
<p class="quiet">単位は学習系列。末尾は3,841〜4,096手。769〜1,024手での主判定も同じ件数です。「次の手へ」は256手にわたって個別の変更同士がつながる場合。「便益を伴う鎖」は各変更が相手の印を実際に増やし、最大4手の間隔でつながる周期上の経路を探した追加解析です。両列は別の基準です。</p></div>
<div class="grid"><article class="box"><h3 class="accent">4手後に戻る ／ 規則122</h3><p>送り方を変えると両隣の印が増え、その効果が4手後に同じ地点の判断まで戻りました。全体の印は130個と255個を往復し、方針を含む状態は4手で一巡します。</p></article>
<article class="box"><h3 class="ochre">同時に変えて失敗する ／ 規則22</h3><p>左右が同時に一人を助けようとすると、送り方が揃い続けて相手は消灯したままです。Bの1,573系列で続いた直後への鎖はすべてこの型です。</p></article></div>
</section>
<section><div class="kicker">介入の再生　 / 　実測した分岐を比較</div><h2>一度の変更だけを取り消す</h2>
<div class="box"><div class="controls"><button id="r122" aria-pressed="true">規則122　4手の周期</button><button id="r22" aria-pressed="false">規則22　2手の周期</button></div>
<div class="controls"><label for="fork">比較相手</label><select id="fork"><option value="cancel">一地点の変更を取り消す</option><option value="cancel_marks">変更は記憶し、相手への効果だけ消す</option><option value="hold_all">全地点の変更を一度保留する</option></select></div>
<p id="descr"></p><div class="ruler"><label for="lag">介入から</label><input type="range" min="0" max="12" step="1" value="4" id="lag"><output id="time" for="lag" class="chip"></output></div>
<figure><svg id="chart" viewBox="0 0 730 148" role="img" aria-label="対象地点で方針変更が必要だった時点。上は実際、下は介入時"></svg><figcaption>塗りつぶした丸は対象地点に変更の必要が生じた手。白丸は不要。最初の手では決定後に介入します。</figcaption></figure>
<div class="scroll"><table><thead><tr><th>分岐</th><th>変更が必要な向き</th><th>左右の印</th><th>全体の印</th><th>判断を変えたい地点数</th></tr></thead><tbody id="compare"></tbody></table></div>
<p class="note" id="caseText"></p></div></section>
<section><div class="kicker">追加解析　 / 　周期上の因果関係</div><h2>影響が戻るまでの時間を変える</h2>
<div class="box"><div class="ruler"><label for="limit">許容する間隔の上限</label><input type="range" min="1" max="8" value="4" id="limit"><output id="limitText" class="chip" for="limit"></output></div>
<div class="scroll"><table><thead><tr><th>条件</th><th>すべての鎖</th><th>毎回、相手の印が増える</th><th>直前は変更なし</th><th>右の2条件を両立</th></tr></thead><tbody id="delayed"></tbody></table></div>
<p class="quiet">前の手で変更していなかった地点に限ると、便益と両立する鎖は全ての条件で0系列でした。「増える」はその一地点の変更を取り消した場合との差です。全体の印が時間とともに増え続けるという意味はありません。</p>
</div></section>
<section><div class="kicker">対照条件　 / 　3,841〜4,096手</div><h2>競合を解消すると、更新は止まる</h2>
<div class="box"><div class="controls"><label for="mode">条件</label><select id="mode">
<option value="mutual">相互作用あり</option><option value="original">元の Yada</option><option value="no_action">判断を送信に反映しない</option><option value="no_return">実際の結果を判断に戻さない</option>
<option value="no_collision">同じ相手への同時変更を一つに限定</option><option value="resolve_after768">769手目から同時変更を一つに限定</option>
<option value="blank">初期の印なし</option><option value="two">起点を2個に変更</option><option value="three">起点を3個に変更</option><option value="left">初期は左だけに送信</option></select></div>
<div class="scroll"><table><thead><tr><th>条件</th><th>毎手変更</th><th>次の手へ続く鎖</th><th>全点維持</th><th>平均の印数</th></tr></thead><tbody id="controls"></tbody></table></div>
<p class="note" id="controlText"></p></div></section>
<section><h2>この実験で言える範囲</h2>
<p>主試験では、同じ規則を学んだ系列は同じ経過をたどります。全24,576件の学習結果に現れた規則は11種類で、全て固定点か周期に入りました。繰り返し起こる必要と、新しい状況を作り続けることは区別できます。</p>
<details open><summary>自省・利他・自己更新の定義</summary><p>自省は、自分だけが左右への送信の可否を変えたら相手はどうなるかの点検です。利他は相手に印が届くことを目標にします。更新するのは各地点が記憶する2ビットの送信方針で、学習した局所規則と記号写像は固定です。入力を切った後、正解・報酬・追加の不足・乱数・φの波は与えていません。自省の判断基準は実験者が与えました。</p></details>
<details><summary>どの変更が次の判断を生んだか</summary><p>ある地点の変更を取り消した分岐と、その記憶を残して相手への効果だけを消した分岐を作り、それぞれを自律的に進めます。実際に生じた後の変更が、両分岐でその地点・その時刻に不要になった場合に結びました。遅れて生じる関係には、ほかの地点を介する影響や時刻のずれも含まれます。</p><p>1〜8手の追加検査では、全状態の一致で検出した周期を使い、変更した地点と周期内の時刻を頂点として、繰り返し通れる経路を調べました。規則122は周期内758件の変更のうち248件で個別の便益が正、同じ地点へ4手後に戻る有益な関係が246件でした。</p></details>
<details><summary>検算と限界</summary><p>元の学習結果24,576件を照合し、11規則の主試験を別実装で検算しました。規則122の1〜4手後の因果関係3,226件も全件一致しました。これは定義した人工モデルの挙動です。人間の倫理や認知についての検証には当たりません。</p></details>
</section></main><footer>Yada ｜ 合成実験　・　Rust と Python で検算　・　<a href="https://github.com/boijaaa/shanti-shanti-shanti/blob/7692ffbf56df1a8a3b0367395a0037b599cd5d7c/experiments/yada/Yada-Experiment/yada.rs">元の学習コード</a></footer>
<script>
const el=id=>document.getElementById(id), n=x=>Number(x).toLocaleString('ja-JP');
const cases=@@CASES@@,delays=@@LAG@@,totals=@@TOTALS@@;
let rule=122;
function setcase(r){
 rule=r;el('r122').setAttribute('aria-pressed',r===122);el('r22').setAttribute('aria-pressed',r===22);
 el('lag').value=r===122?4:2;el('fork').value='cancel';draw();
}
function draw(){
 let fork=el('fork').value, h=Number(el('lag').value), rows=['keep',fork].map(b=>cases.filter(q=>q[0]===rule&&q[9]===b));
 el('time').textContent=h+'手後　／　'+rows[0][h][1]+'手目';
 el('descr').textContent=rule===122?'267手目に地点1の送り方を変えたとき、左右の地点0・2と、その後の地点1の判断を追います。':'769手目に地点127と129が同時に地点128への送信を変えます。地点127の判断と、その両隣を追います。';
 let svg='<rect x="'+(95+49*h)+'" y="5" width="42" height="135" fill="#eaf1ec" rx="9"/>';
 rows.forEach((rr,i)=>{
 let color=i?'#a74b22':'#006c60',y=64+i*52;
 svg+='<text x="4" y="'+(y+6)+'" font-size="19" font-weight="600" fill="'+color+'">'+(i?'介入':'実際')+'</text>';
 rr.forEach((r,j)=>{let x=116+j*49;
 if(i===0)svg+='<text x="'+x+'" y="29" font-size="16" text-anchor="middle" fill="#344952">'+r[1]+'</text>';
 svg+='<circle cx="'+x+'" cy="'+y+'" r="12" fill="'+(r[4]?color:'#fff')+'" stroke="'+color+'" stroke-width="2"/>';});});
 el('chart').innerHTML=svg;
 el('compare').innerHTML=rows.map((a,i)=>{let r=a[h];return '<tr><th class="'+(i?'ochre':'accent')+'">'+(i?'介入':'実際')+'</th><td>'+['なし','左','右','両方'][r[4]]+'</td><td>'+[r[5],r[6]].map(v=>v?'点灯':'消灯').join(' ／ ')+'</td><td>'+r[7]+'</td><td>'+r[8]+'</td></tr>'}).join('');
 el('caseText').textContent=rule===122?'267手目の変更で両隣が点灯し、合計は253個から255個に。271手目には同じ地点で両方向の変更が必要です。どちらの個別介入でも271手目の変更は消え、別の手には変更が残ります。':'片方だけの変更を一度止めると、全地点で770手目を最後に方針変更が止まります。両方を同時に止めた場合は、同じ問題が残り、更新は続きます。';
}
function displayLag(){let h=Number(el('limit').value);el('limitText').textContent=h+'手以内';el('delayed').innerHTML=delays.filter(r=>r[0]===h).map(r=>'<tr><th>'+r[5]+'</th><td>'+n(r[1])+'</td><td class="accent">'+n(r[2])+'</td><td>'+n(r[3])+'</td><td>'+n(r[4])+'</td></tr>').join('')}
function controls(){
 let mode=el('mode').value;
 el('controls').innerHTML=totals.filter(r=>r[0]===mode).map(r=>'<tr><th>'+r[1]+'</th><td>'+n(r[2])+'</td><td>'+n(r[3])+'</td><td class="accent">'+n(r[4])+'</td><td>'+Number(r[5]).toFixed(2)+'</td></tr>').join('');
 el('controlText').textContent=({mutual:'Fでは568系列が方針を修正し、3,528系列は最初から修正不要でした。全4,096系列が全点維持に達し、方針の更新は止まりました。',original:'送信を両方向に固定します。Fの3,528系列が全点維持を達成しました。',blank:'中央の最初の印もなくすと、どの系列でも自発的な起動はありません。',no_action:'方針を内部で変更しても、常に両側に送ります。実際の相手への効果を通る因果鎖は構造上なくなります。',no_return:'実際の結果の代わりに元規則だけを動かしたコピーを観察します。方針が動き続けても、実際の結果を経由する因果鎖はありません。',two:'起点を61・195にすると、Fの規則222で3系列に連鎖が生じました。',three:'起点を0・70・201にすると、Fでも3系列に連鎖が生じました。規則90は4,096手まで再訪未確認です。',left:'初期の送信方針を左だけに変えても、直後の鎖が続いた系列数は主試験と同じです。'})[mode]||'同じ相手への同時変更を一つに限ると、全条件で末尾の方針変更が止まりました。';
}
el('r122').onclick=()=>setcase(122);el('r22').onclick=()=>setcase(22);
el('lag').oninput=draw;el('fork').onchange=draw;el('limit').oninput=displayLag;el('mode').onchange=controls;
setcase(122);displayLag();controls();
</script></body></html>'''
out=out.replace('右の2条件を両立','両条件を満たす')
scores=[[r[k] for k in ['mode','condition','tail_every','tail_chain','tail_full','tail_mean_marks']] for r in summary]
out=out.replace('@@MAIN@@',''.join(line(x) for x in summary if x['mode']=='mutual'))
for key,obj in [('CASES',data),('LAG',lag),('TOTALS',scores)]:
    out=out.replace('@@'+key+'@@',json.dumps(obj,ensure_ascii=False,separators=(',',':')))
assert '@@' not in out
Path('Yada-Renewal.html').write_text(out,encoding='utf-8')
