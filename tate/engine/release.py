"""使い方: python3 engine/release.py posts/<ID> "YYYY-MM-DD HH:MM"(Threads) "YYYY-MM-DD HH:MM"(Instagram)
検証に合格した回だけを GitHub に置き、承認待ちの列（queue/index.json）に載せる。投稿はしない"""
import sys, subprocess, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent)); from core import *
P = pathlib.Path(sys.argv[1]); ROOT = pathlib.Path(__file__).resolve().parent.parent; REPO = ROOT.parent
def git(*a): return subprocess.run(['git', *a], cwd=REPO, check=True, capture_output=True, text=True).stdout.strip()
def push():
    for _ in range(4):
        if subprocess.run(['git', 'push', 'origin', 'HEAD:main'], cwd=REPO).returncode == 0: return
        git('pull', '--rebase', 'origin', 'main')
    sys.exit('pushできない')
if subprocess.run([sys.executable, str(ROOT / 'engine/verify.py'), str(P)]).returncode: sys.exit('検証に合格していないため、公開の列に載せない')
pl = jload(P / 'payload.json'); assert pl['qa']['manifest_sha256'] == sha(P / 'manifest.json')
git('add', str(P.resolve())); git('commit', '-m', f'縦型決算 {P.name} 画像と検証記録'); push(); c = git('rev-parse', 'HEAD')
q = ROOT / 'queue/index.json'; Q = jload(q) if q.exists() else {'items': []}
pl.update(base=f'https://raw.githubusercontent.com/Taisoi/ig-fujiyama-posts/{c}/tate/posts/{P.name}/', schedule={'threads': sys.argv[2], 'instagram': sys.argv[3]})
Q['items'] = [pl] + [i for i in Q['items'] if i['id'] != P.name][:7]; jdump(Q, q)
git('add', str(q)); git('commit', '-m', f'縦型決算 {P.name} 承認待ちの列へ'); push(); print('承認待ちの列に載せた', pl['base'])
