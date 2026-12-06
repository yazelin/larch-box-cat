// 開發日誌用的公開站截圖：1280×800（2 倍像素），每張是某一區塊從標題開始的一屏。
// PLAYWRIGHT_BROWSERS_PATH=/tmp/duel-playwright node vn/test/devlog_shots.mjs <站台網址> <輸出資料夾>
import { chromium } from 'playwright';
import fs from 'fs';
const [base, out] = process.argv.slice(2); fs.mkdirSync(out, { recursive: true });
const b = await chromium.launch(); const ctx = await b.newContext({ viewport: { width: 1280, height: 800 }, deviceScaleFactor: 1.25, reducedMotion: 'reduce' });
const shots = [['01-top', '', null], ['02-why', '', '#why'], ['03-news', '', '#news'], ['04-play', '', '#play'], ['05-story', 'story/c.html', null],
  ['06-making', 'making.html', 'h2:has-text("那張紙條")'], ['07-ui', 'making.html', 'h2:has-text("介面也是蠟筆畫的")'], ['08-adopt', '', '#adopt'], ['09-end', 'end.html', null]];
for (const [name, path, sel] of shots) {
  const p = await ctx.newPage(); await p.goto(base + path, { waitUntil: 'networkidle' });
  for (let y = 0; y < 40; y++) { await p.evaluate(() => scrollBy(0, 600)); await p.waitForTimeout(80); }  // 先捲到底讓 lazy 圖載完，版面才不會再動
  await p.waitForLoadState('networkidle'); await p.evaluate(() => scrollTo(0, 0)); await p.waitForTimeout(300);
  if (sel) { await p.locator(sel).first().evaluate(e => { const y = e.getBoundingClientRect().top + scrollY - 70; scrollTo(0, y); }); }
  await p.waitForTimeout(800); await p.waitForLoadState('networkidle');
  await p.screenshot({ path: `${out}/${name}.png` }); console.log(name); await p.close();
}
await b.close();
