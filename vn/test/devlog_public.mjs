// 沒登入讀公開的開發日誌：頁面打得開、文章裡的圖都載入（naturalWidth>0）。node vn/test/devlog_public.mjs <網址>
import { chromium } from 'playwright';
const url = process.argv[2]; const b = await chromium.launch(); const ctx = await b.newContext({ viewport: { width: 1280, height: 900 } });
const p = await ctx.newPage(); const st = []; p.on('response', r => { if (r.url().includes('box-cat-devlog')) st.push(r.status()); });
const res = await p.goto(url, { waitUntil: 'networkidle' });
for (let i = 0; i < 60; i++) { await p.evaluate(() => scrollBy(0, 700)); await p.waitForTimeout(120); }
for (const h of await p.$$('img[src*="box-cat-devlog"]')) { await h.scrollIntoViewIfNeeded(); await p.waitForTimeout(400); }
await p.waitForLoadState('networkidle'); await p.waitForTimeout(1500);
const imgs = await p.evaluate(() => [...document.images].filter(i => i.src.includes('box-cat-devlog')).map(i => [i.src.split('box-cat-devlog-')[1], i.complete && i.naturalWidth > 0]));
const title = await p.title(); const h = await p.evaluate(() => document.body.innerText.includes('問問附近的動物之家缺什麼'));
console.log('HTTP', res.status(), '|', title, '| 新句', h); const uniq = new Map(imgs); console.log('文章圖', uniq.size, '張，載入失敗：', [...uniq].filter(x => !x[1]).map(x => x[0]));
console.log([...uniq.keys()].sort().join(' ')); console.log('圖片回應狀態', [...new Set(st)]);
await p.screenshot({ path: 'review/devlog/public-top.png' }); await b.close();
