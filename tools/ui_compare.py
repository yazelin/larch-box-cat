#!/usr/bin/env python3
"""草圖跟 Larch 實機截圖並排：review/ui/compare-<畫面>.png（左草圖、右實機；有雲端截圖就排第三欄）。用法：python3 tools/ui_compare.py"""
import os
from PIL import Image, ImageDraw, ImageFont
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); U = os.path.join(R, "review/ui")
F = ImageFont.truetype(os.path.join(U, "Iansui-Regular.ttf"), 28)
for s in ("title", "dialogue", "choice"):
    cols = [(t, p) for t, p in (("草圖", f"{U}/{s}.png"), ("Larch 本機", f"{U}/larch/local/{s}.png"), ("Larch 雲端", f"{U}/larch/cloud/{s}.png")) if os.path.exists(p)]
    W, H = 1280, 720; sheet = Image.new("RGB", (W * len(cols) + 20 * (len(cols) - 1), H + 50), "white"); d = ImageDraw.Draw(sheet)
    for i, (t, p) in enumerate(cols):
        sheet.paste(Image.open(p).convert("RGB").resize((W, H)), (i * (W + 20), 50)); d.text((i * (W + 20) + 10, 8), t, fill="black", font=F)
    sheet.thumbnail((2400, 2400)); sheet.save(f"{U}/compare-{s}.png"); print(f"review/ui/compare-{s}.png", len(cols), "欄")
