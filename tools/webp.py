#!/usr/bin/env python3
"""art/cg/<id>.png → art/web/<id>.webp（≤1600 寬，q85）。只轉比 webp 新的。用法：python3 tools/webp.py"""
import glob, os
from PIL import Image
os.makedirs("art/web", exist_ok=True)
for p in sorted(glob.glob("art/cg/*.png")):
    if p.endswith(".old.png"): continue
    o = "art/web/" + os.path.basename(p)[:-4] + ".webp"
    if os.path.exists(o) and os.path.getmtime(o) >= os.path.getmtime(p): continue
    im = Image.open(p).convert("RGB"); im.thumbnail((1600, 1600)); im.save(o, "WEBP", quality=85); print(o)
