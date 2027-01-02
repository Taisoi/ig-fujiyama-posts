"""使い方: python3 engine/verify.py posts/<ID>   すべて合格したときだけ qa.json に status=pass を書く"""
import sys, pathlib, re, datetime
sys.path.insert(0, str(pathlib.Path(__file__).parent)); from core import *
P = pathlib.Path(sys.argv[1]).resolve(); ng, log = [], {}
facts, spec = jload(P / 'facts.json'), jload(P / 'spec.json'); F = facts['facts']
# 1 二重読み取り：別の担当が原典だけを見て読んだ facts_b.json と全件一致
try: B = jload(P / 'facts_b.json')['facts']
except FileNotFoundError: B = {}; ng.append('二重読み取りの facts_b.json がない')
ok = 0
for k, f in F.items():
    for q in ('label', 'value', 'unit', 'period', 'source', 'url'):
        if f.get(q) in (None, ''): ng.append(f'{k}: {q} が空')
    if k not in B: ng.append(f'{k}（{f["label"]}）: 2人目の値がない'); continue
    b = B[k].get('value')
    if f.get('sign') and isinstance(b, (int, float)): b = abs(b)  # 支出・費用を△で書く原典。金額の大きさで照合
    if b != f['value']: ng.append(f'{k}（{f["label"]}）: 不一致 1人目{f["value"]} / 2人目{B[k].get("value")}')
    elif len(str(B[k].get('quote', ''))) < 4: ng.append(f'{k}: 2人目の原文の写しがない')
    else: ok += 1
log['二重読み取り'] = f'{ok}/{len(F)}件一致'
# 2 検算：facts の関係式と、文章の主張（増えた・減った・最大など）
C = Ctx(facts); n = 0
for c in spec['checks']:
    try: r = C.ev(c['expr'])
    except Exception as e: r = f'計算できない {e}'
    if r is True: n += 1
    else: ng.append(f'検算NG「{c["name"]}」: {c["expr"]} → {r}')
if len(spec['checks']) < 12: ng.append('検算が12件未満')
log['検算'] = f'{n}/{len(spec["checks"])}件合格'
# 3 画像が今の facts・spec から作られたものか
M = jload(P / 'manifest.json')
if M['facts_sha256'] != sha(P / 'facts.json') or M['spec_sha256'] != sha(P / 'spec.json'): ng.append('画像を作ったあとに数字か文章が変わっている（作り直す）')
for f, h in M['files'].items():
    if sha(P / f) != h: ng.append(f'{f}: 画像が変わっている')
if len(M['files']) != 30: ng.append('画像が30枚ではない')
# 4 完成画像の検査：制作に関わらない担当の review.json（全ページ）
try: R = jload(P / 'review.json')
except FileNotFoundError: R = {'pages': {}}; ng.append('完成画像の検査 review.json がない')
if R.get('manifest_sha256') != sha(P / 'manifest.json'): ng.append('review.json が今の画像に対する検査ではない')
good = 0
for f in M['files']:
    r = R['pages'].get(f)
    if not r: ng.append(f'{f}: 画像の検査がない')
    elif r.get('verdict') != 'ok': ng.append(f'{f}: {r.get("issue")}')
    else: good += 1
log['完成画像の検査'] = f'{good}/{len(M["files"])}枚合格'
if M.get('captions_sha256') != sha(P / 'captions.txt'): ng.append('投稿文が画像と別の版になっている')
rc = R.get('captions') or {}
if rc.get('verdict') != 'ok': ng.append('投稿文の独立検査に合格していない：' + str(rc.get('issue') or '未検査'))
log['投稿文の検査'] = '2/2本合格' if rc.get('verdict') == 'ok' else '0/2本合格'
cap = spec['caption']
for m in ('threads', 'instagram'):
    for b in lint(cap[m], spec.get('literals', [])): ng.append(f'投稿文に手入力の数字（{m}）: {b}')
    t = C.t(cap[m]); lim = 500 if m == 'threads' else 2200
    if len(t) > lim: ng.append(f'投稿文が長い（{m} {len(t)}字／上限{lim}）')
qa = {'status': 'ng' if ng else 'pass', 'id': P.name, 'checked_at': datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9))).isoformat(timespec='seconds'), 'log': log, 'ng': ng, 'manifest_sha256': sha(P / 'manifest.json')}
jdump(qa, P / 'qa.json'); print(qa['status'], log); print('\n'.join(ng)); 
if not ng:
    jdump({'id': P.name, 'title': spec['title'], 'company': facts['company'], 'code': facts['code'], 'qa': qa, 'files': M['files'], 'caption': {m: C.t(cap[m]) for m in cap}, 'sources': sorted({f['url'] for f in F.values()}),
      'facts_table': [[f['label'], f['period'], f'{f["value"]:,}', f['unit']] for f in F.values()]}, P / 'payload.json')
sys.exit(1 if ng else 0)
