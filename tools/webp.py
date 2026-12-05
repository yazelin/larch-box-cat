#!/usr/bin/env python3
"""art/cg/<id>.png → art/web/<id>.webp：寬 1280（等比），一律從原檔 PNG 重新編碼，不拿舊 WebP 再壓。
蠟筆紙紋很吃容量，依序試，第一個 ≤200 KB 的就用：
  不降噪 q82→60；輕降噪（高斯 0.5）q72→50；再輕降噪（0.7）q70→46。降噪不超過 0.7（再大就糊了）。
都不到 200 KB 時取最後一個，超過 250 KB 會標示（上傳腳本擋關）。
用法：python3 tools/webp.py [--all] [id…]   （預設只轉比 webp 新的）"""
import glob, io, os, sys
from concurrent.futures import ProcessPoolExecutor
from PIL import Image, ImageFilter
W, TARGET, HARD = 1280, 200 * 1024, 250 * 1024
STEPS = [(0, q) for q in range(82, 59, -4)] + [(0.5, q) for q in range(72, 49, -4)] + [(0.7, q) for q in range(70, 45, -4)]

def conv(p):
    o = "art/web/" + os.path.basename(p)[:-4] + ".webp"
    im0 = Image.open(p).convert("RGB")
    if im0.width > W: im0 = im0.resize((W, round(im0.height * W / im0.width)), Image.LANCZOS)
    cache = {}
    for r, q in STEPS:
        im = cache.setdefault(r, im0.filter(ImageFilter.GaussianBlur(r)) if r else im0)
        buf = io.BytesIO(); im.save(buf, "WEBP", quality=q, method=6)
        if buf.tell() <= TARGET: break
    tmp = o + ".tmp"; open(tmp, "wb").write(buf.getvalue()); os.replace(tmp, o)  # 換新檔，不就地截斷（hardlink 不跟著變）
    return f"{o} {im0.size[0]}x{im0.size[1]} blur{r} q{q} {buf.tell()//1024}KB" + ("  !!超過 250KB" if buf.tell() > HARD else "")

if __name__ == "__main__":
    os.makedirs("art/web", exist_ok=True)
    force = "--all" in sys.argv; ids = [a for a in sys.argv[1:] if not a.startswith("-")]
    todo = []
    for p in sorted(glob.glob("art/cg/*.png")):
        if p.endswith(".old.png"): continue
        n = os.path.basename(p)[:-4]
        if n == "cat_ref" or (ids and n not in ids): continue
        o = "art/web/" + n + ".webp"
        if not force and not ids and os.path.exists(o) and os.path.getmtime(o) >= os.path.getmtime(p): continue
        todo.append(p)
    with ProcessPoolExecutor(6) as ex:
        for line in ex.map(conv, todo): print(line, flush=True)
