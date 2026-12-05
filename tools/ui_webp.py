#!/usr/bin/env python3
"""介面零件（art/ui/cut/*.png，已去背）轉成 Larch 用的 WebP：art/ui/web/<名字>.webp，等比縮到顯示尺寸的兩倍以內（以 1920 寬畫面算：圖示顯示約 79px→160、名牌 300px→420、選項 660px→900），不拉伸。
用到哪些零件、叫什麼名字照 PARTS；改了零件重跑，再跑 tools/link_local.sh。"""
import os
from PIL import Image
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PARTS = {  # 輸出名: (切出來的檔, 最長邊)
    "panel": ("ui_panel_0", 1400), "name": ("ui_name_1", 420), "title_tag": ("ui_name_0", 900),
    "btn0": ("ui_buttons_0", 900), "btn1": ("ui_buttons_1", 900), "btn2": ("ui_buttons_2", 900),
    **{f"ic_{k}": (f"ui_icons_{i}", 160) for i, k in enumerate(["save", "load", "history", "auto", "skip", "hide", "title", "settings"])},
}
os.makedirs(os.path.join(R, "art/ui/web"), exist_ok=True)
for out, (src, edge) in PARTS.items():
    im = Image.open(os.path.join(R, "art/ui/cut", src + ".png")).convert("RGBA")
    im.thumbnail((edge, edge), Image.LANCZOS)
    p = os.path.join(R, "art/ui/web", out + ".webp"); im.save(p, "WEBP", quality=88, method=6)
    print(out, im.size, os.path.getsize(p) // 1024, "KB")
