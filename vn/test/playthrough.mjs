// 《第一個上車的是我》本機通關測試：從標題一路點到片尾。
// 用法：PLAYWRIGHT_BROWSERS_PATH=/tmp/duel-playwright node vn/test/playthrough.mjs <預覽網址> --sniff|--shy [截圖資料夾]
// --sniff：互動二全選「聞一下」；--shy：全選「縮回去」。記下每一句、每個選擇、每次換背景，走到回標題或卡住為止。
import { chromium } from 'playwright';
import fs from 'fs';
const URL0 = process.argv[2] || 'http://127.0.0.1:5181/';
const mode = process.argv.includes('--shy') ? 'shy' : 'sniff';
const firstOnly = process.argv.includes('--first-choice');  // 只驗到第一個選項頁的底圖就停（負控制用）
const shots = process.argv.find((a, i) => i > 2 && !a.startsWith('--'));
if (shots) fs.mkdirSync(shots, { recursive: true });
const browser = await chromium.launch({ args: ['--mute-audio', '--autoplay-policy=no-user-gesture-required'] });
const page = await browser.newPage({ viewport: { width: 1280, height: 720 } });
// 素材載不到也算失敗：記下 mp3／webp 的 4xx、5xx 與連線失敗，順便記下播到哪些音效
const bad = [], heard = new Set(), hosts = {}, other = new Set(), fetchedAt = {};
page.on('requestfinished', r => { fetchedAt[r.url()] = Date.now(); });  // 每個網址最後一次從網路抓完的時間（跨 frame；快取命中不會有請求）
page.on('response', r => { const u = r.url(); if (/\.(mp3|webp)(\?|$)/.test(u)) { const h = new URL(u).host; hosts[h] = (hosts[h] || 0) + 1; if (h !== 'cdn.jsdelivr.net') other.add(u.split('?')[0]); if (r.status() >= 400 && !u.includes('/sfx/menu-')) bad.push(r.status() + ' ' + u); const m = u.match(/(sfx|bgm)-(\w+)\.mp3/); if (m) heard.add(m[1] + '-' + m[2]); } });
const aborted = []; let logRef = null;  // 瀏覽器自己取消的串流請求（例如停掉配樂）不算載不到，但記下發生在紀錄第幾行之後
page.on('requestfailed', r => { if (!/\.(mp3|webp)(\?|$)/.test(r.url())) return; const e = r.failure()?.errorText || '';
  if (/ERR_ABORTED/.test(e)) aborted.push(`第 ${logRef?.length ?? 0} 行之後（${logRef?.at(-1) || '開場'}）取消 ${r.url().split('/').pop()}`); else bad.push('失敗 ' + e + ' ' + r.url()); });
await page.goto(URL0); await page.waitForTimeout(6000);
const pf = () => page.frames().find(f => f.url().includes('/play/')) || page.mainFrame();
// 自訂標題與對話框在 srcdoc iframe 裡（vn/ui/），所以每個 frame 都要找
const inFrames = async (fn, arg) => { const out = []; for (const f of page.frames()) { try { out.push(await f.evaluate(fn, arg)); } catch (e) {} } return out; };
const clickText = async (re) => (await inFrames((src) => {
  const r = new RegExp(src);
  const b = [...document.querySelectorAll('button')].find(x => r.test(x.textContent.replace(/\s/g, '')) && !x.disabled && !x.hidden && x.getClientRects().length);
  if (b) { b.click(); return b.textContent.trim(); } return null;
}, re.source)).find(Boolean) || null;
await clickText(/^開始(遊戲)?$/); await page.waitForTimeout(3000);
const state = async () => {
  const parts = await inFrames(() => {
    const vis = (e) => e && e.getClientRects().length && !e.closest('[hidden]');
    const sp = document.querySelector('[data-larch-slot="speaker"]'), tx = document.querySelector('[data-larch-slot="text"]');
    const n = (vis(sp) && getComputedStyle(sp).visibility !== 'hidden' ? sp.textContent : '') || document.querySelector('.vn2-nameplate b')?.textContent || '';
    const x = (vis(tx) ? tx.textContent : '') || document.querySelector('.vn2-text')?.textContent || '';
    const btns = [...document.querySelectorAll('button')].filter(b => vis(b) && !b.hidden).map(b => b.textContent.replace(/\s/g, '')).filter(Boolean);
    const bg = [...document.querySelectorAll('img,[style*="background-image"]')].map(e => e.src || e.style.backgroundImage).find(s => /(\/cg\/|\/art\/web\/|\d_(?!ic_)[a-z]\w*\.webp)/.test(s || '')) || '';  // 本機 local/cg/<id>.webp；jsDelivr …/art/web/<id>.webp；雲端 …/<數字>_<id>.webp
    return { line: x ? (n ? n.trim() + '：' : '') + x.trim() : '', btns, bg: (bg.match(/(?:cg\/|art\/web\/|\d_)([a-z]\w*)\.webp/) || [])[1] || '' };
  });
  return { line: parts.map(p => p.line).find(Boolean) || '', btns: parts.flatMap(p => p.btns), bg: parts.map(p => p.bg).find(Boolean) || '' };
};
const log = []; logRef = log; let endDone = false; let last = '', same = 0, ended = false, choices = 0, lastBg = '', failed = '', blackT = 0;
const EXTRA = /套用結果並繼續|結束小遊戲|略過小遊戲/;  // 片尾按一次「結束」就要走，Larch 自己的第二顆鈕出現就算失敗
for (let step = 0; step < 3000; step++) {
  const s = await state();
  if (s.bg && s.bg !== lastBg) {
    if (lastBg === 'end_black') log.push(`[黑畫面停了 ${((Date.now() - blackT) / 1000).toFixed(1)} 秒，期間一直點畫面]`);
    if (s.bg === 'end_black') { blackT = Date.now(); if (shots) await page.screenshot({ path: `${shots}/${mode}-black.png` }); }
    if (s.bg === 'end_meitan' && shots) { await page.waitForTimeout(2500); await page.screenshot({ path: `${shots}/${mode}-end_meitan.png` }); }
    log.push(`[背景 ${s.bg}]`); lastBg = s.bg; }
  if (s.line.endsWith('在她旁邊坐下來。') && shots && !fs.existsSync(`${shots}/${mode}-f8last.png`)) await page.screenshot({ path: `${shots}/${mode}-f8last.png` });
  if (s.btns.some(b => /^(開始(遊戲)?|再看一次)$/.test(b)) && log.length > 30) { ended = true; break; }
  if (endDone && s.btns.some(b => EXTRA.test(b))) { failed = '按了結束還出現第二顆鈕：' + s.btns.filter(b => EXTRA.test(b)).join('、'); if (shots) await page.screenshot({ path: `${shots}/${mode}-second-button.png` }); break; }
  if (!endDone && s.btns.includes('結束')) { endDone = true;  // 片尾 miniGame 卡（內嵌公開站片尾頁）：截圖、按結束送 larch:complete
    await page.waitForTimeout(7000); if (shots) await page.screenshot({ path: `${shots}/${mode}-endsite.png` });
    const fb = (await inFrames(() => { const e = document.getElementById('fb'); return e ? e.classList.contains('on') : null; })).find(x => x !== null);
    log.push(`[片尾內嵌頁 ${fb ? '退路（網站沒載入）' : '已載入'}]`);
    const sf = page.frames().find(f => f.url().startsWith('https://yazelin.github.io/larch-box-cat/'));
    if (sf) {  // 真正的公開站片尾頁：記網址，捲動看 scrollY 有沒有變
      const y0 = await sf.evaluate(() => scrollY), el = await sf.frameElement(), bx = await el.boundingBox();
      await page.mouse.move(640, 300); await page.mouse.wheel(0, 900); await page.waitForTimeout(1200);
      const y1 = await sf.evaluate(() => scrollY), h = await sf.evaluate(() => document.documentElement.scrollHeight), bx1 = await el.boundingBox();
      // 殼可能把 iframe 撐到內容全高、由外層捲：內頁 scrollY 加上 iframe 往上移的距離才是畫面實際捲了多少
      const moved = Math.round((y1 - y0) + (bx.y - bx1.y));
      log.push(`[片尾公開站 ${sf.url()}　畫面捲了 ${moved}px（內頁 scrollY ${y0}→${y1}、iframe 頂 ${Math.round(bx.y)}→${Math.round(bx1.y)}、頁高 ${h}）${moved > 0 ? '能捲' : '捲不動'}]`);
      if (moved <= 0) failed = '片尾公開站捲不動';
      if (shots) await page.screenshot({ path: `${shots}/${mode}-endsite-scrolled.png` });
    } else { log.push('[片尾沒有載入 yazelin.github.io 的公開站]'); failed = '片尾沒有顯示公開站'; }
    if (s.btns.some(b => EXTRA.test(b))) log.push('[片尾頁上看得到 Larch 的鈕：' + s.btns.filter(b => EXTRA.test(b)).join('、') + ']');
    await clickText(/^結束$/); log.push('[按 結束]'); await page.waitForTimeout(3000);
    if (shots) await page.screenshot({ path: `${shots}/${mode}-after-end.png` }); continue;
  }
  const pick = (w) => s.btns.find(b => b.endsWith(w)) ? w : null;
  const want = pick(process.argv.includes('--bad') ? '如果那天早上……' : '晚安') || pick('爬進紙箱') || pick('躲進箱子') || (mode === 'sniff' ? pick('聞一下') : pick('縮回去'));
  if (want) {
    const seenAt = Date.now();
    if (shots && choices < 9) await page.screenshot({ path: `${shots}/${mode}-choice${choices}.png` });
    // 選項鈕要有蠟筆紙條底圖：讀 computed background-image，實際載一次，naturalWidth>0 才算
    const bgs = (await inFrames(async (seenAt) => { const out = [];
      for (const b of document.querySelectorAll('[data-larch-ui="choice"]')) { if (!b.getClientRects().length) continue;
        const bi = getComputedStyle(b).backgroundImage, u = (bi.match(/url\("?([^")]+)"?\)/) || [])[1];
                const w = u ? await new Promise(r => { const im = new Image(); im.onload = () => r(im.naturalWidth); im.onerror = () => r(0); im.src = u; setTimeout(() => r(0), 15000); }) : 0;
        out.push({ text: b.textContent.trim(), bg: bi.slice(0, 120), u, w }); }
      return out; }, seenAt)).flat();
    for (const x of bgs) x.late = x.u && fetchedAt[x.u] ? fetchedAt[x.u] - seenAt : null;  // null＝這次遊玩沒從網路抓過（快取）
    const nobg = bgs.filter(x => !x.w);
    log.push(`[選項底圖 ${bgs.length} 顆：${bgs.map(x => `${x.text}=${x.w ? x.w + 'px ' + (x.late == null ? '快取 ' : `網路（選項出現 ${x.late}ms 時抓完）`) + new URL(x.bg.match(/url\("?([^")]+)/)[1]).host : '沒有（' + x.bg + '）'}`).join('、')}]`);
    if (!bgs.length || nobg.length) { failed = `選項鈕沒有底圖：${bgs.length ? nobg.map(x => x.text).join('、') : '找不到選項鈕'}`; break; }
    // 選項出現時底圖要已經在快取裡（標題畫面先載過同一個網址）；選項出現前 1.5 秒內才從網路抓完，表示玩家會先看到沒有紙條的字
    const slow = URL0.includes('127.0.0.1') ? [] : bgs.filter(x => x.late != null && x.late > -1500);  // 本機預覽不會預載，這項只驗雲端
    if (slow.length) { failed = `選項出現時底圖才在抓：${slow.map(x => x.text + ' ' + x.late + 'ms').join('、')}`; break; }
    if (firstOnly) { ended = true; log.push('[--first-choice：第一個選項頁驗完就停]'); break; }
    await clickText(new RegExp(want + '$')); log.push(`[選 ${want}]`); choices++; await page.waitForTimeout(1200); last = ''; continue;
  }
  if (s.line !== last) { if (s.line) log.push(s.line); last = s.line; same = 0; } else if (++same > 60) { if (shots) await page.screenshot({ path: `${shots}/${mode}-stuck.png` }); log.push(`[卡住時的按鈕：${s.btns.join('|')}　背景：${s.bg}]`); break; }
  const adv = (await inFrames(() => { const b = document.querySelector('[data-larch-action="advance"]'); if (b && b.getClientRects().length) { b.click(); return true; } return false; })).some(Boolean);
  if (!adv && !s.line) { await page.mouse.click(640, 360); log.push('[只看圖的頁：點畫面]'); await page.waitForTimeout(800); }  // 有字的 CG 先給一頁沒有對話框的看圖頁
  else if (!adv) await pf().evaluate(() => document.querySelector('.vn2-box')?.click()).catch(() => {});
  await page.waitForTimeout(250);
}
const lines = log.filter(l => !l.startsWith('['));
console.log(log.join('\n'));
if (bad.length) { failed = (failed ? failed + '；' : '') + `素材載不到 ${bad.length} 個`; console.log(bad.join('\n')); }
if (aborted.length) console.log('瀏覽器取消（不算失敗）：\n' + aborted.join('\n'));
console.log('webp／mp3 來源網域：' + JSON.stringify(hosts));
if (other.size) console.log('不是 jsDelivr 的 webp／mp3：\n  ' + [...other].join('\n  '));
console.log(`載到的音檔 ${heard.size} 個：${[...heard].sort().join(' ')}`);
if (failed) ended = false;
console.log(`\n模式 ${mode}　句數 ${lines.length}　選擇 ${choices}　${failed || (ended ? (firstOnly ? '第一個選項頁的底圖都有載入' : '走到片尾，按一次結束就回標題') : '卡住：' + last)}`);
await browser.close();
process.exit(ended ? 0 : 1);
