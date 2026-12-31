// 公開ゲートの再発防止テスト（投稿しない。通信もしない）： node kit/gate/test_gate.js
const fs=require('fs'),path=require('path'),D=__dirname;
const code=fs.readFileSync(path.join(D,'n8n_gate.js'),'utf8').split('// ===== 共通部ここまで')[0]; // n8nで動いているコードそのもの
const rules=JSON.parse(fs.readFileSync(path.join(D,'logic_rules.json'),'utf8'));
const api=new Function('require','Buffer',code+'\nreturn {QA_RULES,qaHash,qaBlock,gateBlock,gateLint,gatePublicText,gatePackage,gateMediaHash,gateRecordError,QA_CHECKS,QA_BASIS};')(require,Buffer);
const fx=JSON.parse(fs.readFileSync(path.join(D,'fixtures.json'),'utf8'));
let ng=0,n=0;function t(name,ok,info){n++;if(!ok)ng++;console.log((ok?'OK  ':'NG  ')+name+(info?'  → '+info:''));}
const img='https://example.test/a.png';const M='a'.repeat(64);
const ok=()=>{const c={};api.QA_CHECKS.forEach(k=>c[k]={result:'ok',note:'前提と数式を独立に確かめて一致'});return c;};
const fmt=ms=>new Intl.DateTimeFormat('sv-SE',{timeZone:'Asia/Tokyo',dateStyle:'short',timeStyle:'short'}).format(new Date(ms));
function row(media,c){const b=media==='instagram'?{'企画ID':'TEST','投稿予定日':'2099-01-01','投稿予定時刻':'07:30','形式':'カルーセル','DriveフォルダURL':'https://example.test/','出力ページ':'1,2','ストーリーズ枚数':'0','ハッシュタグ':''}:{'投稿ID':'TEST','日付':'2099-01-01','予定投稿時刻':'07:30','画像URL':media==='linkedin'?'':img};return Object.assign(b,{'版番号':'2','根拠URL':'https://example.go.jp','根拠確認日時':'2026-12-31'},c);}
function pass(media,c,o){o=o||{};const r=row(media,c);const rec={basis:api.QA_BASIS,reviewer:'独立検査',checks:ok(),mediaHash:media==='linkedin'?'':M};if(o.rec)o.rec(rec);rec.packageHash=api.gatePackage(media,r,rec);Object.assign(r,{'QAステータス':'PASS','公開可否':'可','QA対象ハッシュ':api.qaHash(media,r),'QA有効期限':fmt(Date.now()+3600e3),'QA検査記録':JSON.stringify(rec)});return r;}
const G=(m,r)=>api.gateBlock(m,r,m!=='linkedin');
(async()=>{
console.log('--- 5件＋リール：修正前はFAIL、修正後はPASS（検査記録を同じ条件でそろえた場合）');
fx.forEach(f=>{const b=G(f.media,pass(f.media,f.before)),a=G(f.media,pass(f.media,f.after));t(f.name+' 修正前が止まる',!!b,b);t(f.name+' 修正後が通る',a==='',a);});
console.log('--- 修正後でも、検査記録が無い・不足・不合格なら止まる');
const f=fx[0];let r;
r=pass(f.media,f.after);delete r['QA検査記録'];t('論理検査の記録なし',!!G(f.media,r),G(f.media,r));
api.QA_CHECKS.forEach(k=>{r=pass(f.media,f.after,{rec:x=>x.checks[k]={result:'ng',note:'前提を変えると結論が崩れる'}});t(k+' が不合格',!!G(f.media,r),G(f.media,r));});
r=pass(f.media,f.after,{rec:x=>x.checks.source_current={result:'ok',note:'OK'}});t('根拠の記載が不足',!!G(f.media,r),G(f.media,r));
r=pass(f.media,f.after,{rec:x=>x.reviewer='制作担当'});t('制作担当の自己検査',!!G(f.media,r),G(f.media,r));
console.log('--- ハッシュ不一致・期限切れ・差し替え');
for(const [k,v] of [['本文',f.after['本文']+'。'],['セルフリプライ','別の返信'],['画像URL','https://example.test/b.png'],['版番号','3'],['根拠URL','https://example.go.jp/other'],['予定投稿時刻','12:30']]){r=pass(f.media,f.after);r[k]=v;t('検査後に「'+k+'」を変更',!!G(f.media,r),G(f.media,r));}
r=pass(f.media,f.after);r['QA有効期限']=fmt(Date.now()-60e3*5);t('QA期限切れ',/期限切れ/.test(G(f.media,r)),G(f.media,r));
r=pass(f.media,f.after);r['QAステータス']='REVISE';t('旧PASSの失効',!!G(f.media,r),G(f.media,r));
r=pass(f.media,f.after);r['ステータス']='承認済';r['QA有効期限']='2020-01-01 00:00';t('承認済みでも期限切れなら止まる',!!G(f.media,r),G(f.media,r));
console.log('--- 画像・動画の中身');
const A=Buffer.alloc(2000,1),B=Buffer.alloc(2000,2);r=row('threads',f.after);
const h1=await api.gateMediaHash(async()=>A,'threads',r),h2=await api.gateMediaHash(async()=>B,'threads',r);t('同じURLでも中身が変われば指紋が変わる',h1!==h2);
let e='';try{await api.gateMediaHash(async()=>{throw new Error('404')},'threads',r)}catch(x){e=x.message}t('画像の取得失敗は例外（対象だけ停止）',e==='404',e);
console.log('--- 1本が止まっても、ほかは通る');
const rows=[pass('threads',fx[0].before),pass('threads',fx[0].after)];t('合格した投稿だけが残る',rows.filter(x=>!G('threads',x)).length===1);
t('Instagram用の規則とn8nの規則が同じ',JSON.stringify(rules)===JSON.stringify(api.QA_RULES));
t('本人確認済みでも不合格の項目があれば止まる',(()=>{const x=pass('threads',fx[0].after,{rec:v=>v.checks.pl_bs_cf={result:'ng',note:'仕訳の影響の説明が誤り'}});x['QAステータス']='HUMAN_OK';return !!G('threads',x)})());
console.log('\n'+(n-ng)+'/'+n+' 件が期待どおり');process.exit(ng?1:0);
})();
