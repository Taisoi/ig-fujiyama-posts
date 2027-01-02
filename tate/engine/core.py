"""縦型決算スライドの共通部品。数字は facts.json の原典値から式で計算し、文章には {{式|書式}} で差し込む。"""
import json, re, math, hashlib, pathlib
from decimal import Decimal, ROUND_HALF_UP
def rnd(x, d=0): return Decimal(repr(float(x))).quantize(Decimal(1).scaleb(-d), rounding=ROUND_HALF_UP)
def _cho(x):  # 百万円 → 兆・億円
    o = int(rnd(abs(x) / 100)); c, k = divmod(o, 10000); s = '▲' if x < 0 and o else ''
    return s + (f'{c}兆{k:,}億円' if c and k else f'{c}兆円' if c else f'{k:,}億円')
def _sgn(v, d, suf):
    r = rnd(v, d); return ('+' if r > 0 else '▲' if r < 0 else '') + f'{abs(r):,.{d}f}' + suf
FMT = {
 'cho': _cho, 'scho': lambda x: ('+' if x > 0 else '') + _cho(x), 'cho0': lambda x: f'{int(rnd(x/1e6)):,}兆円',
 'man0': lambda x: f'{rnd(x,0):,}万円', 'man1': lambda x: f'{rnd(x,1):,}万円', 'man0n': lambda x: f'{rnd(x,0):,}',
 'pct0': lambda x: f'{rnd(x*100,0)}%', 'pct1': lambda x: ('▲' if x < 0 else '') + f'{abs(rnd(x*100,1))}%',
 'chg1': lambda x: _sgn(x * 100, 1, '%'), 'bai1': lambda x: f'{rnd(x,1)}倍', 'bai2': lambda x: f'{rnd(x,2)}倍', 'kai2': lambda x: f'{rnd(x,2)}回',
 'tsuki1': lambda x: f'{rnd(x,1)}か月', 'dai1': lambda x: f'{rnd(x/10,1):,}万台', 'dai0': lambda x: f'{rnd(x/10,0):,}万台',
 'num0': lambda x: f'{rnd(x,0):,}', 'num1': lambda x: f'{rnd(x,1):,}', 'num2': lambda x: f'{rnd(x,2):,}',
}
FMT['sen'] = lambda x: (lambda m, s: f'{m}万{s}千台' if s else f'{m}万台')(*divmod(int(rnd(x)), 10))
def approx(a, b, tol): return abs(a - b) <= tol
def per(m, k): return m * 1e6 / (k * 1e3) / 1e4      # 百万円 ÷ 千台 → 1台あたり万円
class Ctx:
    def __init__(s, facts):
        s.v = {k: f['value'] for k, f in facts['facts'].items()}
        s.used = set()
    def ev(s, e):
        for n in re.findall(r'[A-Za-z_]\w*', e):
            if n in s.v: s.used.add(n)
        return eval(e, {'__builtins__': {}}, {**s.v, 'approx': approx, 'per': per, 'abs': abs, 'max': max, 'min': min, 'round': round})
    def t(s, text):
        def f(m):
            e, _, fm = m.group(1).rpartition('|')
            if fm not in FMT: raise ValueError('書式がない: ' + m.group(0))
            return FMT[fm](s.ev(e))
        return re.sub(r'\{\{(.+?)\}\}', f, text)
# 直接書いてよい数字（時期・数え方）。これ以外の数字は {{}} か literals に理由つきで書く
ALLOW = [r'20\d\d年\d{1,2}月\d{1,2}日', r'20\d\d年\d{1,2}〜\d{1,2}月', r'20\d\d年\d{1,2}月(期|末)?', r'20\d\d年', r'\d{1,2}月\d{1,2}日', r'\d{1,2}〜\d{1,2}月', r'\d{1,2}月(末|の予想)?', r'第\d四半期', r'（\d{4}）', r'クイズ ?\d', r'(活かし方|競争優位) ?\d', r'[1-9](つ|社|年|項目|か月|台|件|店|人|現場|契約|枚|回|割(弱|超)?|部品|本)(?!\d)', r'(20|10)枚', r'IFRS\d*']
def strip_html(h): return re.sub(r'<[^>]+>', ' ', h)
def lint(text, literals):
    t = strip_html(re.sub(r'\{\{.+?\}\}', '', text))
    for l in literals: t = t.replace(l['text'], '')
    for p in ALLOW: t = re.sub(p, '', t)
    return re.findall(r'.{0,8}[0-9０-９].{0,8}', t)
def sha(p): return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
def jload(p): return json.loads(pathlib.Path(p).read_text())
def jdump(o, p): pathlib.Path(p).write_text(json.dumps(o, ensure_ascii=False, indent=1))

# 事業の利益を台数・店舗数などで割った値を「1つ売ったときの利益」と言わない。減益の理由を1つに決めつけない（2027-01-02 藤山さん指示）
BANNED = re.compile(r'1(台|個|杯|件|本)を?売(った|って|れ)[^。]{0,8}(利益|残る)|売って残る|(減益|利益が減った)の?(理由|原因)は[「]?(原価|為替|関税|資材)[^がと、]{0,3}[。」]|理由は[「]?原価|原価の伸びが原因')
