// 動物之家電話區塊驗收截圖：電腦 1280×800、手機直向 390×844、手機橫向 844×390（片尾頁）。
// PLAYWRIGHT_BROWSERS_PATH=/tmp/duel-playwright node vn/test/shelter_shots.mjs <站台網址> <輸出資料夾>
import { chromium } from 'playwright';
import fs from 'fs';
const [base, out] = process.argv.slice(2); fs.mkdirSync(out, { recursive: true });
const b = await chromium.launch(); const bad = [];
async function shot(name, url, vp, mobile, fn) {
  const ctx = await b.newContext({ viewport: vp, deviceScaleFactor: mobile ? 2 : 1.25, isMobile: mobile, hasTouch: mobile, reducedMotion: 'reduce' });
  const p = await ctx.newPage();
  p.on('response', r => { if (r.status() >= 400) bad.push(`${r.status()} ${r.url()}`); });
  await p.goto(url, { waitUntil: 'networkidle' }); await p.addStyleTag({ content: 'html{scroll-behavior:auto!important}' });
  const info = fn ? await fn(p) : null; await p.waitForTimeout(500);
  await p.screenshot({ path: `${out}/${name}.png`, fullPage: false }); console.log(name, info ?? ''); await ctx.close();
}
const toSel = sel => async p => { await p.evaluate(s => { const e = document.querySelector(s); scrollTo(0, e.getBoundingClientRect().top + scrollY - 64); }, sel); await p.waitForTimeout(300); return null; };
const D = { width: 1280, height: 800 }, M = { width: 390, height: 844 }, L = { width: 844, height: 390 };
await shot('desk-why', base, D, false, toSel('#why p:last-of-type'));
await shot('desk-shelters', base, D, false, toSel('#shelters'));
await shot('desk-shelters2', base, D, false, async p => { await toSel('#shelters .shelters')(p); await p.evaluate(() => scrollBy(0, 560)); return null; });
await shot('desk-adopt', base, D, false, toSel('#adopt'));
await shot('phone-why', base, M, true, toSel('#why p:last-of-type'));
await shot('phone-shelters', base, M, true, toSel('#shelters'));
await shot('phone-top', base, M, true, null);
// 按 #why 的按鈕真的跳到區塊
await shot('desk-why-click', base, D, false, async p => { await toSel('#why p:last-of-type')(p); await p.click('#why a.play'); await p.waitForTimeout(600);
  return await p.evaluate(() => Math.round(document.getElementById('shelters').getBoundingClientRect().top)); });
for (const [n, vp, m] of [['end-desk', D, false], ['end-phone-land', L, true]]) {
  await shot(n, base + 'end.html', vp, m, async p => { await p.click('details summary'); await p.evaluate(() => { const e = document.querySelector('.hotline'); scrollTo(0, e.getBoundingClientRect().top + scrollY - 20); });
    return await p.evaluate(() => [document.querySelector('details').open, document.querySelectorAll('details a[href^="tel:"]').length]); });
}
console.log('4xx:', bad.length ? bad : 'none'); await b.close();
