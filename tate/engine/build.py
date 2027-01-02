"""使い方: python3 engine/build.py posts/<ID>   facts.json と spec.json から、full/（20枚）と ig/（10枚）の JPEG を作る"""
import sys, re, asyncio, pathlib, shutil
sys.path.insert(0, str(pathlib.Path(__file__).parent)); from core import *
ROOT = pathlib.Path(__file__).resolve().parent.parent; E = ROOT / 'engine'; P = pathlib.Path(sys.argv[1]).resolve()
facts, spec = jload(P / 'facts.json'), jload(P / 'spec.json'); C = Ctx(facts); lits = spec.get('literals', []); errs = []
def T(s):
    for bad in lint(s, lits): errs.append(f'手入力の数字: 「{bad}」（{{{{式|書式}}}} にするか literals に理由を書く）')
    return C.t(s)
def W(e): return float(C.ev(str(e)))
def card(b): return f'<div class="card {b.get("tone","")}"><h3>{T(b["h"])}</h3><p>{T(b["p"])}</p></div>'
def bars(b):
    v = [W(r[1]) for r in b['rows']]; mx = max(abs(x) for x in v); o = '<div class="chart">' + (f'<h3>{T(b["cap"])}</h3>' if b.get('cap') else ''); lw, w = b.get('lw', 230), b.get('w', 420)
    if min(v) < 0:  # マイナスがあるときは、ゼロの線から左右に伸ばす
        neg = max(-x for x in v if x < 0); pos = max([x for x in v if x > 0] + [0]); k1 = w / (neg + pos); z = round(neg * k1)
        for k, r in enumerate(b['rows']):
            hot = k == b.get('hi'); n = max(4, round(abs(v[k]) * k1)); o += f'<div class="zrow"><p class="rl" style="width:{lw}px">{T(r[0])}</p><div class="zb" style="width:{w}px"><i class="{"hot" if hot else ""}" style="left:{z - n if v[k] < 0 else z}px;width:{n}px"></i><u style="left:{z - 1}px"></u></div><p class="rv{" big" if hot else ""}" style="margin-left:20px">{T(r[2])}</p></div>'
        return o + '</div>'
    for k, r in enumerate(b['rows']):
        hot = k == b.get('hi'); o += f'<div class="row"><p class="rl" style="width:{lw}px">{T(r[0])}</p><div class="bar{" hot" if hot else ""}" style="width:{max(4, round(abs(v[k]) / mx * w))}px"></div><p class="rv{" big" if hot else ""}">{T(r[2])}</p></div>'
    return o + '</div>'
def rows(b): return '<div class="list">' + ''.join(f'<div class="li"><div class="ll"><h3>{T(a)}</h3><p>{T(t)}</p></div><p class="lv {c}">{T(v)}</p></div>' for a, t, v, c in b['rows']) + '</div>'
def stack(b):
    v = [W(x[1]) for x in b['parts']]; tot = sum(v); o = f'<div class="blk"><div class="cmp"><h3>{T(b["h"])}</h3>' + (f'<p class="cmr">{T(b["right"])}</p>' if b.get('right') else '') + '</div><div class="stack">'
    for (n, _, c, t), x in zip(b['parts'], v):
        o += f'<div class="seg {c}{" sm" if x / tot < .1 else ""}" style="width:{round(x / tot * 936)}px">' + ('' if x / tot < .05 else f'<p class="sn">{T(n)}</p><p class="sv">{T(t)}</p>') + '</div>'
    return o + '</div></div>'
def towers(b):
    H = 650; o = '<div class="towers">'; S = [sum(W(i[1]) for i in s['items']) for s in b['sides']]
    if abs(S[0] - S[1]) > 1: errs.append(f'BSの左右が合わない {S}')
    for s, tot in zip(b['sides'], S):
        o += f'<div class="tower"><h3>{T(s["h"])}</h3>'
        for n, e, c in s['items']:
            x = W(e); h = round(x / tot * H); o += f'<div class="tb {c}{" sm" if h < 50 else ""}" style="height:{h}px"><p class="tn">{T(n)}' + (f'<br><span class="ta">{FMT["cho"](x)}</span>' if h > 80 else '') + f'</p><p class="tp">{FMT["pct1"](x / tot)}</p></div>'
        o += '</div>'
    return o + '</div>'
def ar(d): return '<svg width="92" height="26" viewBox="0 0 92 26">' + ('<path d="M2 13H76" stroke="#5bb3e7" stroke-width="5"/><path d="M72 2L90 13L72 24Z" fill="#5bb3e7"/>' if d else '<path d="M16 13H90" stroke="#f6861b" stroke-width="5"/><path d="M20 2L2 13L20 24Z" fill="#f6861b"/>') + '</svg>'
def flow(b):
    o = '<div class="flow">'
    for k, n in enumerate(b['nodes']):
        o += f'<div class="node {n.get("tone","")}"><h3>{T(n["h"])}</h3><p>{T(n["p"])}</p></div>'
        if k < len(b['nodes']) - 1: a = b['arrows'][k]; o += f'<div class="arr"><p>{T(a[0])}</p>{ar(1)}{ar(0)}<p class="em">{T(a[1])}</p></div>'
    return o + '</div>'
def eq(b): return '<div class="eq">' + '<p class="ex">×</p>'.join(f'<div class="eb {c}"><p class="en">{T(a)}</p><p class="ev">{T(v)}</p><p class="ed">{T(d)}</p></div>' for a, v, d, c in b['items']) + '</div>'
def diag(b): return '<div class="list">' + ''.join(f'<div class="dg"><p class="dn">{T(a)}</p><div class="dm"><h3>{T(v)}</h3><p>{T(n)}</p></div><p class="dt {dict(注意="w",良好="g").get(m,"n")}">{m}</p></div>' for a, v, n, m in b['items']) + '</div>'
def opts(b): return ''.join(f'<div class="opt"><p class="ok">{k}</p><div class="ot"><h3>{T(a)}</h3><p>{T(d)}</p></div></div>' for k, (a, d) in zip('ABC', b['items']))
def table(b): return '<table><tr>' + ''.join(f'<th>{T(h)}</th>' for h in b['head']) + '</tr>' + ''.join(f'<tr><td class="t1">{T(a)}</td><td class="t2">{T(v)}</td><td>{T(q)}</td></tr>' for a, v, q in b['rows']) + '</table>'
D = dict(card=card, two=lambda b: '<div class="two">' + ''.join(card(x) for x in b['cards']) + '</div>', bars=bars, rows=rows, stack=stack, towers=towers, flow=flow, eq=eq, diag=diag, opts=opts, table=table, note=lambda b: f'<p class="note">{T(b["p"])}</p>')
NAME = '<p class="by">熱血会計おじさんフジヤマ</p>'; LOGO = '<img src="engine/logo.png" width="208" height="40">'
def page(s, n, N, ig):
    body = '\n'.join(D[b['t']](b) for b in s['body']); con = f'<div class="con"><p>{T(s["con_ig"] if ig and "con_ig" in s else s["con"])}</p></div>'
    if s.get('layout') == 'cover':
        return f'<section id="{s["id"]}" class="s"><div class="top"></div><div class="arc"></div><img class="wl" src="engine/wlogo.png" width="312" height="60"><div class="chead"><p class="c1">{T(s["h"])}</p><p class="c2">{T(s["big"])}<span class="c2u">{s["big_unit"]}</span></p><p class="c3">{T(s["sub"])}</p></div><div class="body">{body}</div>{con}<div class="foot"><p class="src">{T(s["src"])}</p>{NAME}<p class="pg">{n}/{N}</p></div></section>'
    last = s.get('layout') == 'check'
    dis = f'<p class="dis">会計・経営教育を目的とした資料であり、特定の金融商品の売買を推奨するものではありません。数値は{spec["as_of"]}までに確認した開示資料に基づきます。</p>' if last else ''
    left = NAME if last else f'<p class="src">{T(s["src"])}</p>'
    lab = s['label_ig'] if ig and 'label_ig' in s else s['label']; h = s['h_ig'] if ig and 'h_ig' in s else s['h']
    return f'<section id="{s["id"]}" class="s"><div class="band"></div><div class="lab"><div class="dash"></div><p class="labt">{T(lab)}</p></div><h2>{T(h)}</h2><p class="sub">{T(s["sub"])}</p><div class="body">{body}</div>{con}{dis}<div class="foot">{left}{LOGO}<p class="pg">{n}/{N}</p></div></section>'
def doc(ids, ig):
    by = {s['id']: s for s in spec['slides']}
    F = 'node_modules/@fontsource/'; imp = ''.join(f'<link rel=stylesheet href="{F}{x}">' for x in ['zen-kaku-gothic-new/700.css', 'zen-kaku-gothic-new/900.css', 'noto-sans-jp/400.css', 'noto-sans-jp/700.css'])
    css = (E / 'deck.css').read_text()
    return f'<!doctype html><html lang=ja><meta charset=utf-8><base href="file://{ROOT}/">{imp}<style>*{{box-sizing:border-box}}body{{margin:0}}section{{width:1080px;height:1350px;position:relative;overflow:hidden}}{css}</style><body>' + ''.join(page(by[i], k, len(ids), ig) for k, i in enumerate(ids, 1))
JS = '''()=>[...document.querySelectorAll('section')].flatMap(s=>{const r=s.getBoundingClientRect(),o=[];const bd=s.querySelector('.body');if(bd.scrollHeight>bd.clientHeight+1)o.push(s.id+' 本文が'+(bd.scrollHeight-bd.clientHeight)+'pxはみ出し');const f=s.querySelector('.foot').getBoundingClientRect();if(f.bottom-r.top>1312)o.push(s.id+' 下端はみ出し '+Math.round(f.bottom-r.top));s.querySelectorAll('p,h2,h3,td').forEach(e=>{const c=document.createRange();c.selectNodeContents(e);const w=c.getBoundingClientRect();if(w.right>r.left+1014)o.push(s.id+' 右にはみ出し '+e.textContent.slice(0,20));const P=e.closest('.seg');if(P&&w.width>P.getBoundingClientRect().width)o.push(s.id+' 帯からはみ出し '+e.textContent)});return o})'''
async def main():
    full = [s['id'] for s in spec['slides']]; ig = spec['ig']
    if len(full) != 20: errs.append(f'20枚ではない: {len(full)}')
    if len(ig) != 10 or any(i not in full for i in ig): errs.append('ig は10枚で、本体にあるIDだけにする')
    H = {'full': doc(full, False), 'ig': doc(ig, True)}
    for h in H.values():
        b = strip_html(re.sub(r'<style>.*?</style>', '', h, flags=re.S)); b = b.replace('強み', '強み')
        for w in ['強い', 'なんです', 'たぶん', '△', '*', '税理士', '公認会計士', '{{']:
            if w in b: errs.append('使わない表現: ' + w)
    (P / 'captions.txt').write_text('\n\n=====\n\n'.join(m + '\n' + T(t) for m, t in spec['caption'].items()))
    for t in [strip_html(h) for h in H.values()] + [(P / 'captions.txt').read_text()]:
        for m in BANNED.finditer(re.sub(r'\s', '', t)): errs.append('使わない言い方: ' + m.group(0))
    if errs: print('\n'.join(dict.fromkeys(errs))); sys.exit(1)
    from playwright.async_api import async_playwright
    async with async_playwright() as p:
        b = await p.chromium.launch(); man = {'id': P.name, 'captions_sha256': sha(P / 'captions.txt'), 'facts_sha256': sha(P / 'facts.json'), 'spec_sha256': sha(P / 'spec.json'), 'files': {}}; over = []
        for k, h in H.items():
            out = P / k; shutil.rmtree(out, ignore_errors=True); out.mkdir(); tmp = ROOT / f'.{k}.html'; tmp.write_text(h)
            g = await b.new_page(viewport={'width': 1080, 'height': 1350}); await g.goto(f'file://{tmp}'); await g.evaluate('document.fonts.ready'); await g.wait_for_timeout(1500)
            if not await g.evaluate("document.fonts.check('900 62px \"Zen Kaku Gothic New\"','経')"): over.append('フォントが読めていない')
            over += await g.evaluate(JS)
            for i, s in enumerate(await g.query_selector_all('section'), 1):
                f = out / f'{i:02d}.jpg'; await s.screenshot(path=str(f), type='jpeg', quality=92); man['files'][f'{k}/{i:02d}.jpg'] = sha(f)
            tmp.unlink()
        await b.close()
    if over: print('\n'.join(over)); sys.exit(1)
    jdump(man, P / 'manifest.json'); unused = sorted(set(C.v) - C.used)
    print('画像を作成:', len(man['files']), '枚', '／使っていない数字:', unused)
asyncio.run(main())
