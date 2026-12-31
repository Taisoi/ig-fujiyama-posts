#!/usr/bin/env python3
"""Threads・X用の縦長画像（1080x1350）を作る。使い方: python3 kit/sns_art.py 入力.json 出力.png
型: quiz（A クイズ）/ story（B 物語）/ versus（C 2人の社長）/ honne（本音）
共通キー: type, tag, head[行の配列。先頭に ! を付けた行はオレンジ], pose, say[1〜2行], note[1〜2行]
 quiz:   rows[[項目,値,強調true/false]] 2〜4行, options[3つ]（正解は入れない）
 story:  steps[{"label","value"}] 3〜4個（valueは数値）, unit, drops[段の間の説明。[1行目,2行目]。steps より1つ少ない], line{"value","label"}（任意）, end[行の配列]（任意。最後に起きたこと）
 versus: left/right {"title","rows"[[項目,値]] 最大5行,"result_label","result"}
 post_text（必須）: 投稿の本文（返信は入れない）。画像の数字が本文に無いとエラーで止まる
 derived（任意）: 本文に無いが、本文の数字だけから計算した途中の数字の配列。検算してから書く
 honne:  pose と head だけの大きな絵
文字がはみ出すと自動で縮め、18px未満になる場合や枠を越えた場合はエラーで止まる。"""
import base64,html,json,pathlib,re,sys,unicodedata
from playwright.sync_api import sync_playwright
K=pathlib.Path(__file__).parent
E=lambda s:html.escape(str(s))
BLUE,ORG,INK,GR='#1F6FA8','#D65A00','#22292D','#4A5459'
CSS=f'''*{{box-sizing:border-box;margin:0}}body{{width:1080px;height:1350px;font-family:"Noto Sans CJK JP","Noto Sans JP";color:{INK};background:#fff;position:relative;overflow:hidden;font-feature-settings:"palt"}}
.g{{position:absolute;left:0;right:0;height:16px;background:linear-gradient(90deg,#5BB3E7,#F467B1,#F6861B)}}.a{{position:absolute}}.f{{white-space:nowrap}}
.h{{left:60px;top:104px;width:960px;font-weight:900;font-size:82px;line-height:1.24;letter-spacing:-1px}}'''
def pose(p):
    f=next((x for x in(K/'poses'/f'{p}.png',K/'poses'/f'{p}.webp') if x.exists()),None)
    if not f: sys.exit(f'ポーズがない: {p}')
    return f'data:image/{f.suffix[1:]};base64,'+base64.b64encode(f.read_bytes()).decode()
def quiz(d):
    n=len(d['rows']);assert 2<=n<=4 and len(d['options'])==3
    r=''.join(f'<div style="display:flex;justify-content:space-between"><span class=f>{E(a)}</span><span class=f style="color:{ORG if len(x)and x[0] else INK}">{E(b)}</span></div>' for a,b,*x in d['rows'])
    o=''.join(f'<div class=a style="left:{60+328*i}px;top:800px;width:304px;height:190px;border:4px solid {BLUE};border-radius:24px;text-align:center"><div style="font-size:42px;font-weight:900;color:#fff;background:{BLUE};border-radius:18px 18px 0 0;line-height:62px">{"ABC"[i]}</div><div style="padding:0 14px"><div class=f data-w=268 style="font-size:66px;font-weight:900;line-height:116px">{E(v)}</div></div></div>' for i,v in enumerate(d['options']))
    return f'<div class=a style="left:60px;top:450px;width:960px;height:300px;background:#F0F6FA;border-radius:28px;padding:20px 44px;display:flex;flex-direction:column;justify-content:space-evenly;font-size:{46 if n<4 else 38}px;font-weight:700">{r}</div>{o}'
def story(d):
    s=d['steps'];n=len(s);assert 3<=n<=4 and len(d['drops'])==n-1
    end=d.get('end');W=(700 if end else 930)/n;y0,H=930,440;m=max(x['value'] for x in s);Y=lambda v:y0-v/m*H;u=d.get('unit','万円')
    X=lambda i:75+W*i;p=f'M{X(0)} {Y(s[0]["value"])}'+''.join(f' H{X(i)} V{Y(s[i]["value"])}' for i in range(1,n))+f' H{X(n)}'
    fs=min(42,W/5.4);t=''
    for i,x in enumerate(s):
        c=ORG if i==n-1 else INK;v=x['value'];yy=Y(v)+fs*1.45
        if yy>y0-8: yy=Y(v)-16
        t+=f'<text x={X(i)+W/2} y={yy} font-size={fs} text-anchor=middle fill="{c}">{v:,}{E(u)}</text><text x={X(i)+W/2} y={y0+46} font-size={min(30,W/6.6)} font-weight=500 fill="{GR}" text-anchor=middle>{E(x["label"])}</text>'
    for i,ls in enumerate(d['drops']):
        base=Y(s[i]['value'])+34
        for j,l in enumerate(ls): t+=f'<text x={X(i+1)+18} y={base+j*38} font-size=30 font-weight=700>{E(l)}</text>'
    ln=d.get('line')
    if ln: t+=f'<line x1=60 x2={X(n)} y1={Y(ln["value"])} y2={Y(ln["value"])} stroke="{ORG}" stroke-width=5 stroke-dasharray="16 11"/><text x={X(0)+12} y={Y(ln["value"])+38} font-size=28 fill="{ORG}">{E(ln["label"])}</text>'
    if end: t+=f'<rect x=800 y=610 width=220 height=320 rx=20 fill="{ORG}"/>'+''.join(f'<text x=910 y={770-(len(end)-1)*28+i*56} font-size={min(36,196/max(len(l),1))} text-anchor=middle fill="#fff">{E(l)}</text>' for i,l in enumerate(end))
    return f'<svg class=a width=1080 height=1350 style="left:0;top:0" font-family="Noto Sans CJK JP" font-weight=900 fill="{INK}"><path d="{p} V{y0} H{X(0)} Z" fill="#DCECF7"/><path d="{p}" fill=none stroke="{BLUE}" stroke-width=9 stroke-linejoin=round /><line x1=60 x2=1020 y1={y0} y2={y0} stroke="#8A949A" stroke-width=3 />{t}</svg>'
def versus(d):
    out=''
    for x,c,bg,k in((60,ORG,'#FDF3EB','left'),(555,BLUE,'#EEF6FB','right')):
        q=d[k];assert len(q['rows'])<=5
        r=''.join(f'<div style="padding:13px 0;border-bottom:2px solid #CFD9DF"><div class=f data-w=409 style="font-size:32px;display:flex;justify-content:space-between;gap:14px"><span>{E(a)}</span><b>{E(b)}</b></div></div>' for a,b in q['rows'])
        out+=f'<div class=a style="left:{x}px;top:326px;width:465px;height:680px;background:{bg};border-radius:28px;overflow:hidden"><div style="background:{c};padding:20px"><div class=f data-w=425 style="font-size:42px;font-weight:900;color:#fff;text-align:center">{E(q["title"])}</div></div><div style="padding:14px 28px">{r}</div><div class=a style="left:0;right:0;bottom:20px;text-align:center;padding:0 20px"><div class=f data-w=425 style="font-size:30px;font-weight:700">{E(q["result_label"])}</div><div class=f data-w=425 style="font-size:78px;font-weight:900;color:{c};line-height:1.2">{E(q["result"])}</div></div></div>'
    return out
def numcheck(d):
    N=lambda s:set(re.findall(r'\d+(?:\.\d+)?',unicodedata.normalize('NFKC',s).replace(',','')))
    def strs(o):
        if isinstance(o,dict): return [x for k,v in o.items() if k not in('type','pose','post_text','derived') for x in strs(v)]
        if isinstance(o,list): return [x for v in o for x in strs(v)]
        return [] if isinstance(o,bool) or o is None else [str(o)]
    miss=N(' '.join(strs(d)))-N(d['post_text'])-N(' '.join(map(str,d.get('derived',[]))))
    if miss: sys.exit('本文に無い数字: '+'、'.join(sorted(miss)))
def build(d):
    t=d['type'];mx=2 if t=='versus' else 3
    assert len(d['head'])<=mx and len(d['say'])<=2 and len(d['note'])<=2,'行数が多い'
    head=''.join(f'<div class=f data-w=960 style="color:{ORG if l.startswith("!") else INK}">{E(l.lstrip("!"))}</div>' for l in d['head'])
    top=f'<div class="g" style="top:0"></div><div class="a f" data-w=960 style="left:60px;top:50px;font-size:32px;font-weight:500;color:{GR}">{E(d["tag"])}</div>'
    if t=='honne': body=f'<div class="a h" style="top:120px;font-size:92px">{head}</div><img class=a src="{pose(d["pose"])}" style="left:50%;transform:translateX(-50%);top:500px;height:550px">'
    else: body=f'<div class="a h">{head}</div>'+{'quiz':quiz,'story':story,'versus':versus}[t](d)
    L=60 if t=='honne' else 335
    who='' if t=='honne' else f'<img class=a src="{pose(d["pose"])}" style="left:30px;bottom:16px;height:300px;max-width:295px;object-fit:contain;object-position:left bottom;z-index:1"><div class=a style="left:322px;top:1120px;width:30px;height:30px;background:#fff;border-left:4px solid {ORG};border-bottom:4px solid {ORG};transform:rotate(45deg);z-index:2"></div>'
    say=''.join(f'<div class=f data-w={1025-L-64}>{E(l)}</div>' for l in d['say']);note=''.join(f'<div class=f data-w={1025-L}>{E(l)}</div>' for l in d['note'])
    return f'''<html lang=ja><meta charset=utf-8><style>{CSS}</style><body>{top}{body}<div class=a style="left:0;right:0;top:1040px;height:294px;background:#FFF3E8;z-index:0"></div>{who}
<div class=a style="left:{L}px;top:1072px;width:{1025-L}px;height:128px;background:#fff;border:4px solid {ORG};border-radius:26px;display:flex;flex-direction:column;justify-content:center;padding:0 28px;font-size:36px;font-weight:900;line-height:1.35;z-index:1">{say}</div>
<div class=a style="left:{L}px;top:1212px;font-size:23px;color:{GR};line-height:1.45;z-index:1">{note}</div><div class=a style="bottom:26px;right:50px;font-size:24px;font-weight:700;z-index:1">熱血会計おじさんフジヤマ</div><div class=g style="bottom:0;z-index:2"></div></body></html>'''
FIT='''()=>{let bad=[];for(const e of document.querySelectorAll('[data-w]')){const w=+e.dataset.w;let s=parseFloat(getComputedStyle(e).fontSize);const m=()=>{const r=document.createRange();r.selectNodeContents(e);return Math.max(e.scrollWidth,r.getBoundingClientRect().width)};while(m()>w+1&&s>18){s-=1;e.style.fontSize=s+'px'}if(m()>w+1)bad.push(e.textContent)}
for(const t of document.querySelectorAll('svg text')){const b=t.getBoundingClientRect();if(b.right>1040||b.left<40)bad.push(t.textContent)}return bad}'''
if __name__=='__main__':
    d=json.load(open(sys.argv[1]));numcheck(d)
    with sync_playwright() as p:
        ex=next((x for x in('/usr/bin/google-chrome','/usr/bin/chromium') if pathlib.Path(x).exists()),None)
        b=p.chromium.launch(args=['--no-sandbox'],**({'executable_path':ex} if ex else {}));g=b.new_page(viewport={'width':1080,'height':1350})
        g.set_content(build(d));g.wait_for_timeout(300);bad=g.evaluate(FIT)
        if bad: sys.exit('はみ出し: '+' / '.join(bad))
        g.screenshot(path=sys.argv[2]);print('OK',sys.argv[2])
