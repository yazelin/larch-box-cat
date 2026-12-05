// 公開站截圖：python3 -m http.server 5190 --bind 127.0.0.1（在 site/dist）起站後
// PLAYWRIGHT_BROWSERS_PATH=/tmp/duel-playwright node vn/test/site_shots.mjs http://127.0.0.1:5190/ <輸出資料夾>
import { chromium } from 'playwright';
import fs from 'fs';
const [base, out] = process.argv.slice(2); fs.mkdirSync(out, { recursive: true });
const b = await chromium.launch();
for (const [name, path, w, h, full] of [['index', 'index.html', 1280, 720, false], ['story-f', 'story/f.html', 1280, 720, false],
  ['making', 'making.html', 1280, 720, false], ['sources', 'sources.html', 1280, 720, false],
  ['end-1280', 'end.html', 1280, 720, true], ['end-phone', 'end.html', 844, 390, false], ['end-phone-scrolled', 'end.html', 844, 390, false]]) {
  const p = await b.newPage({ viewport: { width: w, height: h } });
  await p.goto(base + path); await p.waitForTimeout(1500);
  if (name === 'end-phone-scrolled') await p.mouse.wheel(0, 1400), await p.waitForTimeout(600);
  await p.screenshot({ path: `${out}/${name}.png`, fullPage: full });
  console.log(name, await p.evaluate(() => document.documentElement.scrollHeight)); await p.close();
}
await b.close();
