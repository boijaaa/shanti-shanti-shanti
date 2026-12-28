from summarize import rows,DOSES,CRITERIA
from pathlib import Path
import json
arms={'varied':'手元の別課題で学ぶ','replay':'第1世代が完成形だけを再生','trace':'最後の状態をそのまま続ける','thin':'印を一つ残して再実演','remix':'最後の状態から実演例を内部生成','remix_replay':'内部生成後、第1世代が完成形だけを再生','one_word':'記号を一種類に固定','finished':'完成形だけを模倣','shuffled':'入力と出力の対応をずらす','frozen':'受け手の学習を停止','compact5':'識別しやすい5例を用意','perfect':'最初の主体だけ完全にする'}
metrics={'complete':'全8配置と全256記号','single':'一つの印から広げる','spread':'全8配置で広げる','identity':'全256記号を保つ','equivalent':'起点と同じ挙動を再現'}
arr={}
for r in rows('results/summary'):
 key='.'.join(r[k] for k in ('arm','metric','condition'))
 arr.setdefault(key,[]).append([int(r[k]) for k in ['fixed','nodes','any_path','entire']])
examples={}
for r in rows('results/trees'):
 if r['run']=='8':
  for k in CRITERIA:examples[r['arm']+'.'+k+'.'+r['condition']]=int(r[k],16)
def options(d):return ''.join(f'<option value="{k}">{v}</option>' for k,v in d.items())
def tbl(c):
 q=arr['varied.complete.'+c]
 return '<tr><th>'+c+'　'+str(DOSES[c])+'例</th>'+''.join('<td>'+format(a[0],',')+'</td>' for a in q)+f'<td>{q[-1][2]:,}</td></tr>'
html='''<!doctype html><html lang="ja"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>受け手も教えられるか ｜ Yada</title>
<style>
*{box-sizing:border-box}body{margin:0;color:#172d38;background:#f6f6f0;font:16px/1.8 system-ui,"Yu Gothic",sans-serif;font-variant-numeric:tabular-nums}
main,header>div,footer{max-width:1010px;padding:0 25px;margin:auto}header{background:#102e38;color:white;padding:31px 0 37px;border-top:5px solid #87dbc0}
h1,h2,h3,p{margin:0}h1{font-size:clamp(26px,4.5vw,41px);line-height:1.4;margin:16px 0}h2{font-size:clamp(21px,3vw,26px);line-height:1.55;margin:4px 0 12px}h3{font-size:17px;margin-bottom:6px}
.meta{font-size:12px;font-weight:700;letter-spacing:.13em;color:#94e5ce}header p{color:#def1ec;max-width:870px}section{margin:32px auto}.paper{background:white;border:1px solid #d7e1dc;padding:21px;border-radius:14px;margin-top:14px}strong,.ink{color:#00695e}
.note,small{font-size:13px;color:#516872}.note{margin-top:13px}.scroll{overflow-x:auto}table{width:100%;text-align:right;border-collapse:collapse;font-size:14px;white-space:nowrap}td,th{border-bottom:1px solid #dce7e2;padding:8px 10px}th:first-child{text-align:left}thead{background:#e9f2ed;font-size:13px}#main td:nth-child(4){color:#00695e;background:#edf8ee;font-weight:750}tbody tr:last-child>*{border:0}.grid{display:grid;grid-template-columns:1fr 1fr;gap:15px}label{font-size:13px;display:block;color:#436169}
select{display:block;font:inherit;font-size:14px;border-radius:7px;border:1px solid #9bb2ad;background:#fff;padding:8px;max-width:100%;width:100%;color:#163945}
.fields{display:grid;grid-template-columns:2.1fr 1.4fr .65fr;gap:10px}
svg{width:100%;height:auto;display:block}figure{margin:18px 0 12px}.label{font-size:12px;color:#00695e;font-weight:700;letter-spacing:.09em}
#desc{margin:15px 0;padding:8px 13px;border-left:3px solid #008573;background:#f1f6f2;font-size:14px}
summary{font-weight:700;cursor:pointer}details{margin:14px 0;font-size:14px}details p{margin-top:10px}footer{padding-bottom:35px;font-size:13px;color:#526773}a{color:#00695e}
@media(max-width:660px){main,header>div,footer{padding-left:15px;padding-right:15px}.grid,.fields{grid-template-columns:1fr;gap:5px}.paper{padding:13px}td,th{padding:7px}.scroll th:first-child{position:sticky;left:0;background:#f3f8f4}body{font-size:15px}section{margin:24px auto}}
@media print{header{background:white;color:#163945}header p,.meta{color:#163945}.paper{break-inside:avoid}.scroll{overflow:visible}}
</style></head><body>
<header><div><div class="meta">YADA　 /　 能力の継承　　2026.12.28</div>
<h1>助けられた側も、次の相手に教えられるか</h1>
<p>最初の主体を切り離し、受け手が学んだ操作だけで次の相手を助けられるかを調べました。Fでは、最初の受け手が能力を取得した3,015系列のうち、2,580系列で次の相手も同じ能力を取得しました。受け手に最後の完成形だけを残すと0系列でした。</p></div></header>
<main><section><div class="label">元の回路</div><h2>印は8人先まで届いても、規則は受け手に備わっていた</h2>
<p>最初に印を渡した主体を外し、毎回、直前の送り手も外しました。B〜Fでは、送り手の規則を消しても各4,096系列が8回連続で中継できました。次の相手が印を解釈する規則を持たなければ、全件その場で止まりました。Aは初回から届きません。前回の自省・利他を組み込んだ回路でも同じ結果でした。</p></section>
<section><div class="label">主体別に学習を追加　 /　 主試験</div><h2>最初の主体がいなくても、第2世代に渡せた</h2>
<p>受け手は、手元の課題を助けてもらった前後から変換を学びます。相手が去った後に学習し、さらに別の相手を助けます。合格には、全8配置で正しく印を広げ、どの8ビット記号も保つことを求めました。</p>
<div class="paper scroll"><table id="main"><thead><tr><th>条件</th><th>起点</th><th>第1世代</th><th>第2世代</th><th>第3世代</th><th>第4世代</th><th>第4世代の<br>どれか1人以上</th></tr></thead><tbody>@@TABLE@@</tbody></table>
<p class="note">各条件4,096系列。右端以外は毎回左の子を追った件数。起点から途中の全員が合格した場合だけ数えます。各主体は2人を助ける設定です。</p></div>
<div class="grid"><div class="paper"><h3>Fで能力を持つ人数は <strong>8.64倍</strong></h3><p>全ての枝を含めると、起点の3,523人から第4世代の30,436人へ増えました。第4世代に1人以上残ったのは3,441系列、31人全員が合格したのは31系列です。</p></div>
<div class="paper"><h3>Eで能力を持つ人数は <strong>0.98倍</strong></h3><p>起点の2,041人に対し、第4世代は2,000人でした。個別の経路では失敗が重なっても、枝が二つに分かれるため、全体の人数はほぼ保たれました。</p></div></div></section>
<section><div class="label">比較　 /　 12条件・5種類の判定</div><h2>どの枝で能力が途切れたか</h2>
<div class="paper"><div class="fields"><label>渡し方<select id="arm">@@ARMS@@</select></label><label>合格条件<select id="criterion">@@METRICS@@</select></label><label>実演数<select id="c">@@CONDS@@</select></label></div>
<div id="desc"></div>
<figure><svg id="plot" viewBox="0 0 740 248" role="img" aria-label="系列8の起点と4世代の全31人の合否"></svg>
<figcaption class="note">同じ系列番号8の実例。緑の点は起点から連続で合格、白は不合格、橙色は単独で合格しても祖先に不合格あり。Fの主試験で第4世代に9人残る例を選びました。下表は4,096系列全体です。</figcaption></figure>
<div class="scroll"><table><thead><tr><th>集計範囲</th><th>起点</th><th>第1世代</th><th>第2世代</th><th>第3世代</th><th>第4世代</th></tr></thead><tbody id="sum"></tbody></table></div>
<p class="note">合格者の人数と、合格した系列数を分けています。「起点と同じ挙動」では、起点の誤りをそのまま再現しても合格です。</p></div></section>
<section><div class="label">追加試験　 /　 外から新しい課題を渡さない</div><h2>完成形から、もう一度変化を見せる</h2>
<p>最初の印が広がり切ると、その後は広がる過程が見えません。受け手に印を一つだけ残させると、その人がもう一度実演できました。別の手法では、手元の最終状態と送信方向を使い、ビットを変えた例を作らせました。</p>
<div class="paper"><div class="scroll"><table><thead><tr><th>条件</th><th>そのまま<br>第2世代</th><th>一つに戻す<br>第2世代</th><th>内部生成<br>第2世代</th><th>内部生成<br>第4世代</th></tr></thead><tbody>@@EXTRA@@</tbody></table></div>
<p class="note">前半2列は一つの印から広げる能力だけを評価。後半2列は全8配置・全256記号を要求。いずれも最初から固定した経路を使いました。</p></div></section>
<section><h2>解釈と検算</h2><details open><summary>どこまでが自力か</summary><p>最初の主体への再接続、元の訓練帳の参照、完全な規則の転送、外部からの正解の追加は行いません。受け手全員には同じ学習手続きと、2人に働きかける機会を与えました。内部生成や印の間引きも実験者が追加した処理です。自分で教え方を発明したことや、無期限の増幅は確認していません。</p></details>
<details><summary>内部生成と主試験の違い</summary><p>主試験の受け手は直前の相手が学習に使わなかった記号を持ちます。内部生成では、受け取った最後の13点と記号、送信方向に基づき疑似乱数でビットを反転します。入力分布も変わり、親子の記号が重なる場合もあります。機構の優劣を直接判定する比較にはなりません。</p></details>
<details><summary>検算の範囲</summary><p>以前の24,576件の学習結果と照合し、主試験の全761,856人について、親の出力との整合、入力の分離、全5種類の合否を別実装で検算しました。内部生成も、起点が合格した5,571系列の経路を再構築しました。兄弟や同じ訓練系列は独立試行として扱いません。</p></details></section></main>
<footer>Rust・Python　 /　 合成実験　 /　 <a href="https://github.com/boijaaa/shanti-shanti-shanti/blob/7692ffbf56df1a8a3b0367395a0037b599cd5d7c/experiments/yada/Yada-Experiment/yada.rs">元の学習コード</a></footer>
<script>
const data=@@DATA@@,examples=@@EXAMPLES@@,get=id=>document.getElementById(id), fmt=x=>x.toLocaleString('ja-JP');
const tips={varied:'相手の手元にある、学習に使っていない記号を変換します。',replay:'第1世代が学んだ規則を消し、最後の完成形を繰り返します。第1世代は削除前に採点しました。',trace:'直前の最終状態から続けて変化を見せます。',thin:'最初に見つかる印一つを残し、自分の規則で広げ直します。',remix:'最終状態と左右の送信方向から、内部で試す例を作ります。',remix_replay:'内部で例を作っても、第1世代は最後の完成形しか返せません。',one_word:'同じ記号だけで異なる配置を見せます。',finished:'変換後の姿をそのまま写す練習だけを行います。',shuffled:'変換前と後の対応を一件ずつずらします。0件と1件は変わりません。',frozen:'受け手は学習できず、未学習のままです。',compact5:'起点の実演数だけA〜Fで変えます。以後は毎回、全候補を識別できる5例を使います。誤った規則も正確に伝わります。',perfect:'最初の主体に正しい規則を与え、次の世代が学ぶ難しさだけを調べます。'};
function update(){
 const a=get('arm').value,k=a+'.'+get('criterion').value+'.'+get('c').value,m=examples[k],scores=data[k];
 get('desc').textContent=tips[a];
 let lines='',dots='',pts=[[0,0]],ok=[true];
 for(let i=1;i<=31;i++){
   const g=Math.floor(Math.log2(i)),n=2**g,j=i-n,x=68+664*(j+.5)/n,y=25+g*49,parent=Math.floor(i/2),pass=!!(m&(1<<(i-1)));
   ok[i]=pass&&ok[parent];pts[i]=[x,y];
   if(j===0)dots+='<text x="9" y="'+(y+5)+'" font-size="16" fill="#4d6469">'+(g?'第'+g+'代':'起点')+'</text>';
   if(i>1)lines+='<path d="M'+pts[parent][0]+' '+pts[parent][1]+' L'+x+' '+y+'" stroke="'+(ok[i]?'#369483':'#d6deda')+'" stroke-width="2.4"/>';
   dots+='<circle cx="'+x+'" cy="'+y+'" r="10" stroke="'+(ok[i]?'#006658':'#849895')+'" stroke-width="1.4" fill="'+(ok[i]?'#007967':pass?'#f4ad62':'white')+'"><title>主体 '+i+'　'+(pass?'合格':'不合格')+'</title></circle>';
 }
 get('plot').innerHTML=lines+dots;
 get('sum').innerHTML=['固定した経路の合格系列','合格者数（全ての枝）','1人以上合格した系列','全員合格した系列'].map((s,i)=>'<tr><th>'+s+'</th>'+scores.map(line=>'<td>'+fmt(line[i])+'</td>').join('')+'</tr>').join('');
}
for(let id of ['arm','criterion','c'])get(id).onchange=update;
get('c').value='F';update();
</script></body></html>'''
extra=''
for c in DOSES:
 nums=[arr[k+'.'+c][i][0] for k,i in [('trace.single',2),('thin.single',2),('remix.complete',2),('remix.complete',4)]]
 extra+='<tr><th>'+c+'</th>'+''.join(f'<td>{n:,}</td>' for n in nums)+'</tr>'
for k,s in [('TABLE',''.join(tbl(c) for c in DOSES)),('EXTRA',extra),('ARMS',options(arms)),('METRICS',options(metrics)),('CONDS',options({c:f'{c}　{n}回' for c,n in DOSES.items()})),('DATA',json.dumps(arr,separators=(',',':'))),('EXAMPLES',json.dumps(examples,separators=(',',':')))]:
 html=html.replace('@@'+k+'@@',s)
assert '@@' not in html and len(examples)==len(arr)==360
Path('Yada-Relay.html').write_text(html,encoding='utf-8')
