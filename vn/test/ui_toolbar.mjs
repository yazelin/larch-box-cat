// 對話框工具列八顆鈕逐一實按，查播放器真的有反應（不是只看截圖）。用法同 ui_shots.mjs：<網址開頭> <截圖資料夾> [local|cloud]
import { chromium } from 'playwright';
import fs from 'fs';
const [base, out, kind = 'local'] = process.argv.slice(2); fs.mkdirSync(out, { recursive: true });
const url = kind === 'local' ? `${base}?card=A3-001` : `${base}${base.includes('?') ? '&' : '?'}cardId=A3-001`;
const b = await chromium.launch({ args: ['--mute-audio'] });
const page = await b.newPage({ viewport: { width: 1280, height: 720 } });
const frames = () => page.frames();
const ev = async (fn, arg) => { const r = []; for (const f of frames()) { try { r.push(await f.evaluate(fn, arg)); } catch (e) {} } return r; };
const press = (a) => ev((a) => { const x = document.querySelector(`[data-larch-action="${a}"]`); if (x && x.getClientRects().length && !x.closest('nav[aria-label="遊戲選單"]')) { x.click(); return x.getAttribute('aria-pressed') ?? 'clicked'; } return null; }, a).then(r => r.find(v => v != null));
const pressed = (a) => ev((a) => { const x = document.querySelector(`.tools [data-larch-action="${a}"]`); return x ? x.getAttribute('aria-pressed') : null; }, a).then(r => r.find(v => v != null) ?? null);
const has = (sel) => ev((sel) => !!document.querySelector(sel) && document.querySelector(sel).getClientRects().length > 0, sel).then(r => r.some(Boolean));
const esc = async () => { await page.keyboard.press('Escape'); await page.waitForTimeout(800); };
const text = () => ev(() => document.querySelector('[data-larch-slot="text"]')?.textContent || '').then(r => r.find(Boolean) || '');
await page.goto(url); await page.waitForTimeout(7000);
await ev(() => { const x = [...document.querySelectorAll('button')].find(b => /^開始/.test(b.textContent.trim())); x && x.click(); });
await page.waitForTimeout(5000);
const res = [];
for (const [a, sel] of [['save', '[data-larch-ui="save"]'], ['load', '[data-larch-ui="save"]'], ['history', '[data-larch-ui="history"]'], ['settings', '[data-larch-ui="settings"]']]) {
  await press(a); await page.waitForTimeout(1500);
  const ok = await has(sel); await page.screenshot({ path: `${out}/tb-${a}.png` });
  res.push(`${a}：${ok ? '打開了 ' + sel : '沒有反應'}`); await esc();
  if (await has(sel)) { await ev(() => { const h = document.querySelector('[data-larch-ui="save"] > header button, [data-larch-ui="history"] > header button, [data-larch-ui="settings"] > header button'); h && h.click(); }); await page.waitForTimeout(800); }
}
for (const a of ['auto', 'skip']) {
  const t0 = await text(); await press(a); await page.waitForTimeout(a === 'skip' ? 1200 : 4000);
  const on = await pressed(a); const t1 = await text();
  res.push(`${a}：aria-pressed=${on}，四秒內台詞 ${t0 === t1 ? '沒動' : '往前走了'}`);
  await press(a); await page.waitForTimeout(800); res.push(`${a} 再按一次：aria-pressed=${await pressed(a)}`);
}
await press('hide'); await page.waitForTimeout(1200);
const shown = async () => (await ev(() => { const box = document.querySelector('.vn2-box'); if (!box) return null; const r = box.getBoundingClientRect(); const cs = getComputedStyle(box); return r.height > 0 && cs.visibility !== 'hidden' && +cs.opacity > 0.1; })).some(v => v === true);
const hid = !(await shown());
await page.screenshot({ path: `${out}/tb-hide.png` });
res.push(`hide：對話框${hid ? '收起來了' : '還在'}`);
await page.mouse.click(640, 300); await page.waitForTimeout(1200);
res.push(`hide 後點畫面：對話框${(await shown()) ? '回來了' : '沒回來'}`);
await press('title'); await page.waitForTimeout(2500);
const confirmBtn = await ev(() => { const x = [...document.querySelectorAll('button')].find(b => /^(確定|回到標題|返回標題|離開)/.test(b.textContent.trim()) && b.getClientRects().length); if (x) { x.click(); return x.textContent.trim(); } return null; });
await page.waitForTimeout(3000);
res.push(`title：${confirmBtn.find(Boolean) ? '先問「' + confirmBtn.find(Boolean) + '」，按了之後' : ''}${(await has('[data-larch-action="start"]')) ? '回到標題' : '沒回到標題'}`);
await page.screenshot({ path: `${out}/tb-title.png` });
console.log(res.join('\n')); await b.close();
