"""使い方: python3 engine/review.py posts/<ID> <検査担当の result.json> <検査担当が見た画像フォルダ>
画像の中身（sha256）が今の完成画像と同じものだけ、検査結果を review.json に取り込む。何度でも足せる"""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent)); from core import *
P, D = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[3]); M = jload(P / 'manifest.json'); R = jload(sys.argv[2])
H = jload(P / 'reviewed.json') if (P / 'reviewed.json').exists() else {}
for f, r in R['pages'].items():
    if (D / f).exists(): H[sha(D / f)] = {'page': f, **r}
cp = D / 'captions.txt'
if cp.exists() and R.get('captions'): H[sha(cp)] = {'page': 'captions.txt', **R['captions']}
jdump(H, P / 'reviewed.json')
jdump({'manifest_sha256': sha(P / 'manifest.json'), 'pages': {f: H[h] for f, h in M['files'].items() if h in H}, 'captions': H.get(M['captions_sha256'])}, P / 'review.json')
print('検査済み', sum(h in H for h in M['files'].values()), '/', len(M['files'])); print('投稿文:', '検査済み' if M['captions_sha256'] in H else '未検査'); print('未検査:', [f for f, h in M['files'].items() if h not in H])
