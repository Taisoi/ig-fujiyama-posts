// ===== SNS公開ゲート 共通部（QA-20261231）===== 正本：GitHub ig-fujiyama-posts/kit/gate
const qaCrypto = require('crypto');
function qaNorm(v) { return String(v == null ? '' : v).replace(/\r\n?/g, '\n').split('\n').map(function (l) { return l.replace(/[ \t\u3000]+$/, ''); }).join('\n').trim(); }
function qaDate(v) { const m = String(v || '').trim().match(/^(\d{4})[-\/.](\d{1,2})[-\/.](\d{1,2})/); return m ? m[1] + '-' + m[2].padStart(2, '0') + '-' + m[3].padStart(2, '0') : ''; }
function qaTime(v) { const s = String(v || '').trim(); const m = s.match(/^(\d{1,2}):(\d{2})/); if (m) return m[1].padStart(2, '0') + ':' + m[2]; const n = Number(s); if (s !== '' && !isNaN(n) && n > 0 && n < 1) { const t = Math.round(n * 1440); return String(Math.floor(t / 60)).padStart(2, '0') + ':' + String(t % 60).padStart(2, '0'); } return ''; }
function qaThrReply(r) { const l = String(r['セルフリプライ'] || '').trim(); if (l) return l; const memo = String(r['メモ'] || ''); const k = 'セルフリプライ：'; const i = memo.indexOf(k); return i >= 0 ? memo.slice(i + k.length).trim() : ''; }
function qaFields(media, r) {
  if (media === 'threads') return ['threads', qaDate(r['日付']), qaTime(r['予定投稿時刻']), r['本文'], qaThrReply(r), r['画像URL']];
  if (media === 'x') return ['x', qaDate(r['日付']), qaTime(r['予定投稿時刻']), r['本文'], r['画像URL']];
  if (media === 'linkedin') return ['linkedin', qaDate(r['日付']), qaTime(r['予定投稿時刻']), r['本文']];
  return ['instagram', qaDate(r['投稿予定日']), qaTime(r['投稿予定時刻']), r['キャプション'], r['ハッシュタグ'], r['形式'], r['DriveフォルダURL'], r['出力ページ'], r['ストーリーズ枚数']];
}
function qaHash(media, r) { return qaCrypto.createHash('sha256').update(qaFields(media, r).map(qaNorm).join('\n␞\n'), 'utf8').digest('hex'); }
function qaBlock(media, r) {
  const s = String(r['QAステータス'] || '').trim();
  if (s !== 'PASS' && s !== 'HUMAN_OK') return 'QA未合格（' + (s || '未検査') + '）';
  if (String(r['公開可否'] || '').trim() !== '可') return '公開可否が「可」ではない';
  if (String(r['QA対象ハッシュ'] || '').trim() !== qaHash(media, r)) return 'QAのあとに原稿が変わっている（ハッシュ不一致）';
  const e = String(r['QA有効期限'] || '').trim().replace(' ', 'T');
  const exp = Date.parse(e + (/[+Z]/.test(e.slice(10)) ? '' : '+09:00'));
  if (!exp || Date.now() > exp) return 'QAの有効期限切れ（' + (r['QA有効期限'] || '未記入') + '）';
  return '';
}
const QA_BASIS = 'QA-20261231';
const QA_CHECKS = ['terms', 'pl_bs_cf', 'cash_timeline', 'assumptions', 'counterexample', 'source_current', 'surfaces', 'actual_display'];
const QA_RULES = [
 {"id":"L1-廃止資料","all":["金融検査マニュアル"],"none":[],"msg":"廃止済みの金融検査マニュアルを根拠として公開面に引用している。現行の一次資料に差し替える"},
 {"id":"L2-銀行評価の断定","all":["銀行[はが](?:多くの場合|必ず|一律|すべて|全て|通常)[^。\\n]{0,40}(?:差し引|引いて|引き|控除|除いて|ゼロ)"],"none":[],"msg":"銀行の評価を一律の扱いとして断定している。事例の仮定と、返済能力・資産・実績・銀行ごとの判断で変わることを書く"},
 {"id":"L3-粗利と現金の混同","all":["(?:入らなくなる|入ってこない|減る)粗利|粗利[^。\\n]{0,20}(?:入らな|減)","手元資金[はがも]?[^。\\n]{0,20}(?:減|少な)"],"none":["利益への影響"],"msg":"粗利の減少（損益）を手元資金の減少として説明している。利益への影響と、回収・支払日を反映した資金繰りを分ける"},
 {"id":"L4-未請求出荷を損失にしている","all":["請求(?:も|を)?して(?:い)?な|未請求|請求漏れ|請求の?\\s*漏れ|伝票の漏れ","在庫","赤字|利益の減少|同じ額だけずれ"],"none":["売上(?:の)?計上(?:の)?漏れ","売上も"],"msg":"未請求の出荷は売上の計上漏れも検討が必要。在庫の差の全額を利益の減少にできない"},
 {"id":"L5-資金残高の前提なし","all":["架空|説明(?:用|のため)|仮の","(?:手元資金|預金|残高)[^。]{0,40}\\d[\\d,]*(?:万円|百万円|億円)から、?約?\\d[\\d,]*(?:万円|百万円|億円)(?:に|へ)、?減"],"none":["(?:他|ほか|その他)の(?:入出金|純入出金|入金と支払い)","日付順に"],"msg":"資金の残高が減る計算に、他の入出金をどう置いたか（例：差額ゼロの仮定）が書かれていない"},
 {"id":"L6-月末残高と将来残高の混同","all":["月末の(?:計算|残高|試算)[^。\\n]{0,8}(?:合って|正しかった|一致)"],"none":[],"msg":"月末の残高と、翌月の入出金が終わった後の残高を混同している"}
];
function gateSha(s) { return qaCrypto.createHash('sha256').update(s, 'utf8').digest('hex'); }
function gatePublicText(media, r) {
  const p = media === 'instagram' ? [r['タイトル'], r['キャプション'], r['Reel台本'], r['一次資料URL']] : [r['本文'], media === 'threads' ? qaThrReply(r) : ''];
  return p.map(function (v) { return String(v == null ? '' : v); }).join('\n');
}
function gateLint(text) {
  const t = String(text || '');
  return QA_RULES.filter(function (u) { return u.all.every(function (x) { return new RegExp(x).test(t); }) && !u.none.some(function (x) { return new RegExp(x).test(t); }); })
    .map(function (u) { return u.id + '：' + u.msg; });
}
// 検査対象一式の指紋：投稿ID・版・原稿ハッシュ（本文・返信・画像URL・日時）・画像と動画の中身・根拠・検査記録
function gatePackage(media, r, rec) {
  const id = media === 'instagram' ? r['企画ID'] : r['投稿ID'];
  return gateSha([media, id, r['版番号'], qaHash(media, r), rec.mediaHash || '', r['根拠URL'], r['根拠確認日時'], rec.basis, rec.reviewer, JSON.stringify(QA_CHECKS.map(function (k) { const c = (rec.checks || {})[k] || {}; return [k, c.result || '', c.note || '']; }))].map(function (v) { return String(v == null ? '' : v).trim(); }).join('\n␞\n'));
}
// PASSは全項目 ok か na。本人確認（HUMAN）は human も可。ng は承認済みでも公開しない
function gateRecordError(rec, human) {
  if (!rec || rec.basis !== QA_BASIS) return '論理検査の記録がない（基準 ' + QA_BASIS + '）';
  if (!String(rec.reviewer || '').trim() || /制作|生成|producer/.test(String(rec.reviewer))) return '制作と別の検査担当の記録がない';
  for (let i = 0; i < QA_CHECKS.length; i++) {
    const c = (rec.checks || {})[QA_CHECKS[i]] || {};
    if (['ok', 'na'].concat(human ? ['human'] : []).indexOf(c.result) < 0) return '論理検査「' + QA_CHECKS[i] + '」が' + (c.result === 'ng' ? '不合格' : '未記入');
    if (Array.from(String(c.note || '').trim()).length < 8) return '論理検査「' + QA_CHECKS[i] + '」の根拠が不足';
  }
  return '';
}
function gateParse(r) { try { return JSON.parse(String(r['QA検査記録'] || '')); } catch (e) { return null; } }
function gateBlock(media, r, needMedia) {
  const base = qaBlock(media, r);
  if (base) return base;
  const rec = gateParse(r);
  const e = gateRecordError(rec, String(r['QAステータス']).trim() === 'HUMAN_OK');
  if (e) return e;
  if (needMedia && !/^[0-9a-f]{64}$/.test(String(rec.mediaHash || ''))) return '画像・動画の指紋がない';
  if (rec.packageHash !== gatePackage(media, r, rec)) return '検査対象一式（版・根拠・画像・検査記録）が検査時と違う（ハッシュ不一致）';
  const l = gateLint(gatePublicText(media, r));
  if (l.length) return '重大な論理誤りの疑い：' + l[0];
  return '';
}
function gateMediaUrls(media, r) {
  if (media === 'linkedin') return [];
  if (media !== 'instagram') { const u = String(r['画像URL'] || '').trim(); return /^https:\/\//.test(u) ? [u] : []; }
  const b = String(r['DriveフォルダURL'] || '').trim(); const reel = String(r['形式'] || '').indexOf('リール') >= 0;
  const main = reel ? ['reel.mp4', 'reel_cover.jpg'] : String(r['出力ページ']).split(',').map(Number).filter(function (n) { return n > 0; }).map(function (n) { return String(n).padStart(2, '0') + '.jpg'; });
  const sn = Math.max(0, Math.min(5, Number(r['ストーリーズ枚数'] || 0)));
  return main.concat(Array.from({ length: sn }, function (_, i) { return 'story_' + (i + 1) + '.jpg'; })).map(function (f) { return b + f; });
}
// 画像・動画を取得して中身の指紋を作る。1つでも取れなければ例外（＝その投稿だけ止める）
async function gateMediaHash(get, media, r) {
  const urls = gateMediaUrls(media, r); const out = [];
  for (let i = 0; i < urls.length; i++) {
    const b = Buffer.from(await get(urls[i]));
    if (b.length < 1000) throw new Error('取得した素材が小さすぎる: ' + urls[i]);
    out.push(urls[i].split('/').pop() + ' ' + qaCrypto.createHash('sha256').update(b).digest('hex'));
  }
  return urls.length ? gateSha(out.join('\n')) : '';
}
// ===== 共通部ここまで =====
// 入口：mode=record（QA受付から。検査記録を作る）／mode=gate（投稿WFから。公開直前の照合）
const self = this;
async function gateGet(u) { return await self.helpers.httpRequest({ method: 'GET', url: u, encoding: 'arraybuffer', timeout: 60000 }); }
const out = [];
for (const it of $input.all()) {
  const j = it.json || {}; const media = String(j.media || ''); const r = j.row || {}; let reason = '', rec = null;
  try {
    if (['threads', 'x', 'linkedin', 'instagram'].indexOf(media) < 0) throw new Error('媒体が不正');
    const urls = gateMediaUrls(media, r);
    if (j.mode === 'record') {
      const human = j.verdict === 'HUMAN_REVIEW'; const s = j.rec || {};
      rec = { basis: QA_BASIS, reviewer: String(s.reviewer || ''), checks: s.checks || {} };
      const v = JSON.parse(JSON.stringify(rec));
      if (human) Object.keys(v.checks).forEach(function (k) { if ((v.checks[k] || {}).result === 'ng') v.checks[k].result = 'human'; });
      reason = gateRecordError(v, human);
      const l = gateLint(gatePublicText(media, r)); if (!reason && !human && l.length) reason = '重大な論理誤りの疑い：' + l.join(' ／ ');
      rec.mediaHash = await gateMediaHash(gateGet, media, r);
      rec.packageHash = gatePackage(media, r, rec);
    } else {
      reason = gateBlock(media, r, urls.length > 0);
      if (!reason && urls.length && (await gateMediaHash(gateGet, media, r)) !== gateParse(r).mediaHash) reason = '画像・動画の中身が検査時と違う（ハッシュ不一致）';
    }
  } catch (e) { reason = '取得・照合に失敗：' + String((e && e.message) || e).slice(0, 200); }
  out.push({ json: { ok: !reason, reason: reason, recover: reason ? '原因を直し、AI編集長の再検査で合格すれば「承認済」に戻る' : '', media: media, tag: j.tag == null ? '' : j.tag, record: rec ? JSON.stringify(rec) : '' } });
}
return out;
