#!/usr/bin/env python3
"""產公開站草稿：python3 site/build.py [遊玩網址] → site/dist/（不 push，推上公開 repo 要亞澤點頭）
來源表從 docs/sources.md 取；圖從 art/cg、art/test 轉 1200 寬 WebP；產完擋內部主機、本機路徑、金鑰字樣。"""
import os, re, sys, html
from PIL import Image
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
S, D = os.path.join(R, "site"), os.path.join(R, "site/dist")
os.makedirs(os.path.join(D, "img"), exist_ok=True)
src = open(os.path.join(S, "index.src.html"), encoding="utf-8").read()
rows = []
for line in open(os.path.join(R, "docs/sources.md"), encoding="utf-8"):
    c = [x.strip() for x in line.strip().strip("|").split("|")]
    if len(c) == 4 and c[2].startswith("http"):
        rows.append(f'<tr><th>{html.escape(c[0])}</th><td>{html.escape(c[1])}<br><a href="{c[2]}">{html.escape(c[2])}</a></td></tr>')
src = src.replace("{{SOURCES_TABLE}}", "<table>" + "".join(rows) + "</table>")
src = src.replace("{{FOOTER}}", open(os.path.join(S, "_footer.html"), encoding="utf-8").read())
play = sys.argv[1] if len(sys.argv) > 1 else "https://larch.ink/"
src = src.replace("{{PLAY_URL}}", play)
for name in sorted(set(re.findall(r'img/([\w]+)\.webp', src))):
    p = next((os.path.join(R, d, name + ".png") for d in ("art/cg", "art/test") if os.path.exists(os.path.join(R, d, name + ".png"))), None)
    if not p: raise SystemExit(f"找不到圖：{name}")
    im = Image.open(p).convert("RGB"); im.thumbnail((1200, 1200)); im.save(os.path.join(D, "img", name + ".webp"), "WEBP", quality=82)
BLOCK = [r"localhost", r"127\.0\.0\.1", r"192\.168\.", r"/home/", r"\.ddns\.net", r"API_KEY", r"GEMINI", r"cg_jobs", r"\{\{"]
bad = [b for b in BLOCK if re.search(b, src)]
if bad: raise SystemExit(f"擋下：{bad}")
open(os.path.join(D, "index.html"), "w", encoding="utf-8").write(src)
print("site/dist/index.html", len(rows), "筆來源", len(os.listdir(os.path.join(D, "img"))), "張圖")
