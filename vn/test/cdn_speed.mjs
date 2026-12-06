// 翻頁速度：同一張 CG，Larch 媒體庫網址和 jsDelivr 網址交錯抓（每次換新頁、停用快取），量 new Image() 從開始到 onload 的時間，取中位數。
// PLAYWRIGHT_BROWSERS_PATH=/tmp/duel-playwright node vn/test/cdn_speed.mjs [Mbps]   不給 Mbps＝不限速
import { chromium } from 'playwright';
import fs from 'fs';
const mbps = Number(process.argv[2] || 0);
const media = JSON.parse(fs.readFileSync('vn/media.json', 'utf8')), cdn = JSON.parse(fs.readFileSync('vn/cdn.json', 'utf8')).assets;
const pairs = Object.entries(media).filter(([k]) => k.startsWith('local/cg/') && !k.endsWith('_ref.webp'))
  .map(([k, larch]) => [k.slice(9), larch, cdn['art/web/' + k.slice(9)]]).filter(p => p[2]);
const b = await chromium.launch(); const ctx = await b.newContext(); const page = await ctx.newPage();
const cdp = await ctx.newCDPSession(page);
await cdp.send('Network.enable'); await cdp.send('Network.setCacheDisabled', { cacheDisabled: true });
if (mbps) await cdp.send('Network.emulateNetworkConditions', { offline: false, latency: 0, downloadThroughput: mbps * 125000, uploadThroughput: mbps * 125000 });
await page.goto('about:blank');
const t = { larch: [], jsdelivr: [] }; let i = 0;
const load = (u) => page.evaluate((u) => new Promise(res => { const s = performance.now(), im = new Image();
  im.onload = () => res(performance.now() - s); im.onerror = () => res(-1); im.src = u; }), u);
for (const [name, larch, jd] of pairs) {
  const order = i++ % 2 ? [['jsdelivr', jd], ['larch', larch]] : [['larch', larch], ['jsdelivr', jd]];
  for (const [k, u] of order) { const ms = await load(u); if (ms < 0) console.log('載入失敗', k, name); else t[k].push(ms); }
}
await b.close();
const med = a => { const s = [...a].sort((x, y) => x - y); return s[Math.floor(s.length / 2)] / 1000; };
const max = a => Math.max(...a) / 1000;
console.log(`${mbps ? '限速 ' + mbps + ' Mbps' : '不限速'}　${pairs.length} 張`);
for (const k of ['larch', 'jsdelivr']) console.log(`  ${k.padEnd(9)} 中位數 ${med(t[k]).toFixed(2)} 秒　最慢 ${max(t[k]).toFixed(2)} 秒　（${t[k].length} 次）`);
