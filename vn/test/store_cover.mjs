// 商店封面：把標題介面 HTML（vn/project.json 的本機版）用 1920×1080 與 1080×1920 渲染，藏起按鈕，cover 槽放標題圖。
// 先起 larch-preview（127.0.0.1:5181，從 vn/ 供檔）。用法：node vn/test/store_cover.mjs art/store
import { chromium } from 'playwright';
import fs from 'fs';
const out = process.argv[2] || 'art/store'; fs.mkdirSync(out, { recursive: true });
const P = JSON.parse(fs.readFileSync('vn/project.json', 'utf8'));
const html = P.settings.customInterfaces.title.html, cover = '/files/' + P.settings.titleCoverImage;
const b = await chromium.launch();
for (const [name, w, h] of [['cover-16x9', 1920, 1080], ['cover-9x16', 1080, 1920]]) {
  const p = await b.newPage({ viewport: { width: w, height: h } });
  await p.goto('http://127.0.0.1:5181/');
  await p.setContent(html.replace('<head>', '<head><base href="http://127.0.0.1:5181/">'), { waitUntil: 'networkidle' });
  await p.evaluate((c) => { document.querySelector('[data-larch-slot="cover"]').src = c; document.querySelector('nav')?.remove(); }, cover);
  await p.waitForTimeout(1500);
  await p.screenshot({ path: `${out}/${name}.png` }); await p.close();
}
await b.close();
