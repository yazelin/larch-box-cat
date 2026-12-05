// 介面截圖：標題、對話（A3-008 小芽）、選項（C2c-001）、工具列特寫，跟 review/ui/ 草圖並排比。
// 用法：PLAYWRIGHT_BROWSERS_PATH=/tmp/duel-playwright node vn/test/ui_shots.mjs <預覽網址開頭> <輸出資料夾> [local|cloud]
// 本機網址帶 ?card=；雲端網址後面接 &cardId=（播放器先進標題，按開始後從那張卡播）。
import { chromium } from 'playwright';
import fs from 'fs';
const [base, out, kind = 'local'] = process.argv.slice(2); fs.mkdirSync(out, { recursive: true });
const browser = await chromium.launch({ args: ['--mute-audio'] });
const inFrames = async (page, fn, arg) => { const r = []; for (const f of page.frames()) { try { r.push(await f.evaluate(fn, arg)); } catch (e) {} } return r; };
const click = (page, re) => inFrames(page, (src) => { const b = [...document.querySelectorAll('button')].find(x => new RegExp(src).test(x.textContent.replace(/\s/g, '')) && x.getClientRects().length && !x.disabled); if (b) { b.click(); return true; } return false; }, re);
const url = (card) => kind === 'local' ? `${base}?card=${card}` : `${base}${base.includes('?') ? '&' : '?'}cardId=${card}`;
{ // 標題：本機先把跳卡清掉，雲端直接開 playUrl
  if (kind === 'local') await fetch(new URL('/api/lp/card', base), { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: '{"card":null}' });
  const page = await browser.newPage({ viewport: { width: 1280, height: 720 } });
  await page.goto(base); await page.waitForTimeout(8000); await page.screenshot({ path: `${out}/title.png` }); await page.close();
}
for (const [name, card] of [['dialogue', 'A3-008'], ['choice', 'C2c-001']]) {
  if (kind === 'local') await fetch(new URL('/api/lp/card', base), { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ card }) });
  const page = await browser.newPage({ viewport: { width: 1280, height: 720 } });
  await page.goto(url(card)); await page.waitForTimeout(7000);
  await click(page, '^開始'); await page.waitForTimeout(5000);
  await page.screenshot({ path: `${out}/${name}.png` });
  if (name === 'dialogue') await page.screenshot({ path: `${out}/toolbar.png`, clip: { x: 760, y: 600, width: 520, height: 120 } });
  await page.close();
}
await browser.close();
