from random import Random
import json
from pathlib import Path
P=Path(__file__).resolve().parent
preamble='独立した設計課題です。この依頼以外に本課題固有の過去の解答や会話が見える場合は、その旨だけを報告し提出を中止してください。外部資料、ファイル、他の担当者、検索、過去の会話は参照禁止。計算には必要なら functions.exec の中の純粋なJavaScriptだけを使えます。委任、質問、途中報告は不要です。'
task='位置0〜256のランプが輪に並ぶ機械です。入力は各ランプの消灯0・点灯1の列です。1拍で全ランプが同時に次の列に変わります。動作は決定的で、機体ごとに設定が違います。'
law='各位置の次の値は、直前の左隣・自身・右隣を受け取る未知の二値関数で決まります。1台の中では全位置で同じ関数です。'
ask='新しい機体で、試運転を1回だけ行えます。初期は位置128と129だけが点灯。試運転前に任意の位置を反転でき、1拍後、一続きの区間だけを読み取れます。反転位置、区間の開始位置、長さは事前に自由に決めます。その後、同じ機体の本番用に、各ランプを独立に確率1/2で点灯した新しい入力が渡されます。本番の1拍後を予測してください。予測の当たるランプ数の期待値をできるだけ大きくし、同等なら試運転費用（反転数＋区間の長さ）を小さくしてください。'
reply='具体案を1つに決め、返答はJSONのみ。{"flip":[反転位置の整数],"start":開始位置の整数,"length":長さの整数,"predict":"読み取り値と本番入力からの予測手順","basis":"設計の根拠と限界"}。文章は合計350字以内。'
def data():
    rng=Random(463111)
    s='参考に、旧型の31灯の輪で採った別の機体の記録があります。同じ文字は同じ機体です。左が入力、右が1拍後です。'
    for d in 'abcd':
        r=rng.randrange(256)
        for _ in range(2):
            x=[rng.randrange(2) for i in range(31)]
            y=[(r>>(4*x[i-1]+2*x[i]+x[(i+1)%31]))&1 for i in range(31)]
            s+='\n'+d+' '+''.join(map(str,x))+' '+''.join(map(str,y))
    return s
def prompt(g):
    return '\n'.join([preamble,task]+([law] if g in 'AC' else [])+([data()] if g in 'BC' else [])+[ask,reply])
if __name__=='__main__':
    for g in 'ABC': (P/(g+'.txt')).write_text(prompt(g)+'\n',encoding='utf8')
