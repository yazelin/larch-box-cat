// 《帶我一起走》本機通關測試：從標題一路點到片尾。
// 用法：PLAYWRIGHT_BROWSERS_PATH=/tmp/duel-playwright node vn/test/playthrough.mjs <預覽網址> --sniff|--shy [截圖資料夾]
// --sniff：互動二全選「聞一下」；--shy：全選「縮回去」。記下每一句、每個選擇、每次換背景，走到回標題或卡住為止。
import { chromium } from 'playwright';
import fs from 'fs';
const URL0 = process.argv[2] || 'http://127.0.0.1:5181/';
const mode = process.argv.includes('--shy') ? 'shy' : 'sniff';
const shots = process.argv.find((a, i) => i > 2 && !a.startsWith('--'));
if (shots) fs.mkdirSync(shots, { recursive: true });
const browser = await chromium.launch({ args: ['--mute-audio', '--autoplay-policy=no-user-gesture-required'] });
const page = await browser.newPage({ viewport: { width: 1280, height: 720 } });
await page.goto(URL0); await page.waitForTimeout(6000);
const pf = () => page.frames().find(f => f.url().includes('/play/')) || page.mainFrame();
const clickText = (re) => pf().evaluate((src) => {
  const r = new RegExp(src);
  const b = [...document.querySelectorAll('button')].find(x => r.test(x.textContent.replace(/\s/g, '')) && !x.disabled);
  if (b) { b.click(); return b.textContent.trim(); } return null;
}, re.source);
await clickText(/^開始(遊戲)?$/); await page.waitForTimeout(3000);
const state = () => pf().evaluate(() => {
  const n = document.querySelector('.vn2-nameplate b')?.textContent || '', x = document.querySelector('.vn2-text')?.textContent || '';
  const btns = [...document.querySelectorAll('button')].map(b => b.textContent.replace(/\s/g, '')).filter(Boolean);
  const bg = [...document.querySelectorAll('img,[style*="background-image"]')].map(e => e.src || e.style.backgroundImage).find(s => /\/cg\//.test(s || '')) || '';
  return { line: (n ? n + '：' : '') + x, btns, bg: (bg.match(/cg\/([\w]+)\./) || [])[1] || '' };
}).catch(() => ({ line: '', btns: [], bg: '' }));
const log = []; let last = '', same = 0, ended = false, choices = 0, lastBg = '';
for (let step = 0; step < 3000; step++) {
  const s = await state();
  if (s.bg && s.bg !== lastBg) { log.push(`[背景 ${s.bg}]`); lastBg = s.bg; }
  if (s.btns.some(b => /^(開始(遊戲)?|再看一次)$/.test(b)) && log.length > 30) { ended = true; break; }
  const pick = (w) => s.btns.find(b => b.endsWith(w)) ? w : null;
  const want = pick('爬進紙箱') || (mode === 'sniff' ? pick('聞一下') : pick('縮回去'));
  if (want) {
    if (shots && choices < 9) await page.screenshot({ path: `${shots}/${mode}-choice${choices}.png` });
    await clickText(new RegExp(want + '$')); log.push(`[選 ${want}]`); choices++; await page.waitForTimeout(1200); last = ''; continue;
  }
  if (s.line !== last) { if (s.line) log.push(s.line); last = s.line; same = 0; } else if (++same > 25) break;
  await pf().evaluate(() => document.querySelector('.vn2-box')?.click()).catch(() => {});
  await page.waitForTimeout(250);
}
const lines = log.filter(l => !l.startsWith('['));
console.log(log.join('\n'));
console.log(`\n模式 ${mode}　句數 ${lines.length}　選擇 ${choices}　${ended ? '走到片尾回標題' : '卡住：' + last}`);
await browser.close();
process.exit(ended ? 0 : 1);
