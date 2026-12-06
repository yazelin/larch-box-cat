// 本機預覽指定卡截圖：每張先 POST /api/lp/card 跳卡，再開頁截圖（不從標題自動玩過去）。
// HIDE_LP=1 藏掉預覽工具浮動列（商店截圖用）。用法：PLAYWRIGHT_BROWSERS_PATH=/tmp/duel-playwright node vn/test/card_shots.mjs http://127.0.0.1:5181/ <輸出資料夾> 卡號…
import { chromium } from 'playwright';
import fs from 'fs';
const [base, out, ...cards] = process.argv.slice(2); fs.mkdirSync(out, { recursive: true });
const browser = await chromium.launch({ args: ['--mute-audio'] });
const inFrames = async (page, fn) => { for (const f of page.frames()) { try { if (await f.evaluate(fn)) return true; } catch (e) {} } return false; };
for (const card of cards) {
  await fetch(new URL('/api/lp/card', base), { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ card }) });
  const [VW, VH] = (process.env.VIEW || '1280x720').split('x').map(Number);  // VIEW=1920x1080 改視窗尺寸
  const page = await browser.newPage({ viewport: { width: VW, height: VH } });
  await page.goto(`${base}?card=${card}`); await page.waitForTimeout(6000);
  await inFrames(page, () => { const b = [...document.querySelectorAll('button')].find(x => /^開始/.test(x.textContent.replace(/\s/g, '')) && x.getClientRects().length); if (b) { b.click(); return true; } return false; });
  await page.waitForTimeout(5000);
  if (process.env.HIDE_LP) await page.evaluate(() => {  // 商店截圖：藏掉本機預覽工具的浮動列（最外層、沒有包著 iframe 的固定定位元素）
    for (const e of document.body.querySelectorAll('*')) { const cs = getComputedStyle(e); if ((cs.position === 'fixed' || cs.position === 'sticky') && !e.querySelector('iframe') && e.tagName !== 'IFRAME') e.style.display = 'none'; } });
  await page.waitForTimeout(300);
  await page.screenshot({ path: `${out}/${card}.png` }); console.log(card); await page.close();
}
await fetch(new URL('/api/lp/card', base), { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: '{"card":null}' });
await browser.close();
