// 公開站上線檢查：每頁捲到底載完 lazy 圖，任何請求 4xx／5xx 或失敗就判失敗；首頁截電腦與手機各一張。
// PLAYWRIGHT_BROWSERS_PATH=/tmp/duel-playwright node vn/test/site_live.mjs https://yazelin.github.io/larch-box-cat/ <輸出資料夾>
import { chromium } from 'playwright';
import fs from 'fs';
const [base, out] = process.argv.slice(2); fs.mkdirSync(out, { recursive: true });
const pages = ['', 'end.html', 'making.html', 'sources.html', ...'abcdef'.split('').map(c => `story/${c}.html`), 'story/end.html'];
const b = await chromium.launch(); let bad = 0, total = 0;
for (const path of pages) {
  const p = await b.newPage({ viewport: { width: 1280, height: 720 } }); const errs = []; let n = 0;
  p.on('response', r => { n++; if (r.status() >= 400) errs.push(`${r.status()} ${r.url()}`); });
  p.on('requestfailed', r => { const f = r.failure()?.errorText || ''; if (!/ERR_ABORTED/.test(f)) errs.push(`失敗 ${f} ${r.url()}`); });
  await p.goto(base + path, { waitUntil: 'networkidle' });
  for (let y = 0; y < 30; y++) { const done = await p.evaluate(() => { scrollBy(0, innerHeight); return innerHeight + scrollY >= document.body.scrollHeight - 2; }); await p.waitForTimeout(250); if (done) break; }
  await p.waitForLoadState('networkidle');
  const broken = await p.evaluate(() => [...document.images].filter(i => i.complete && i.naturalWidth === 0).map(i => i.src));
  broken.forEach(s => errs.push(`圖壞掉 ${s}`));
  total += n; bad += errs.length;
  console.log(`${errs.length ? '有錯' : '通過'} /${path} 請求 ${n} 個${errs.length ? '\n  ' + errs.join('\n  ') : ''}`);
  await p.close();
}
for (const [name, w, h, mobile] of [['desktop', 1440, 900, false], ['phone', 390, 844, true]]) {
  const ctx = await b.newContext({ viewport: { width: w, height: h }, isMobile: mobile, hasTouch: mobile, deviceScaleFactor: mobile ? 2 : 1 });
  const p = await ctx.newPage(); await p.goto(base, { waitUntil: 'networkidle' }); await p.waitForTimeout(800);
  await p.screenshot({ path: `${out}/live-${name}.png` }); await ctx.close();
}
await b.close();
console.log(`共 ${pages.length} 頁、${total} 個請求、${bad} 個錯誤`); process.exit(bad ? 1 : 0);
