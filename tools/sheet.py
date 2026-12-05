#!/usr/bin/env python3
"""把幾張 CG 拼成 2 欄對照表：python3 tools/sheet.py out.png id1 id2 …（讀 art/cg/<id>.png）"""
import sys
from PIL import Image, ImageDraw
out, ids = sys.argv[1], sys.argv[2:]
W = 900; ims = []
for i in ids:
    im = Image.open(f"art/cg/{i}.png").convert("RGB"); im.thumbnail((W, W)); ims.append((i, im))
h = max(im.height for _, im in ims); rows = (len(ims) + 1) // 2
S = Image.new("RGB", (W * 2 + 10, rows * (h + 30)), "white"); d = ImageDraw.Draw(S)
for k, (i, im) in enumerate(ims):
    x, y = (k % 2) * (W + 10), (k // 2) * (h + 30)
    S.paste(im, (x, y + 28)); d.text((x + 4, y + 6), i, fill="black")
S.save(out)
