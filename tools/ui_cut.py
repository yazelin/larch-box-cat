#!/usr/bin/env python3
"""把 art/ui/<id>.png（洋紅底）去背、切成一個個零件：art/ui/cut/<id>_<n>.png，由上到下、由左到右編號。
洋紅判斷用色相距離（R、B 高、G 低），邊緣半透明、去洋紅溢色。用法：python3 tools/ui_cut.py ui_panel ui_buttons …"""
import os, sys, numpy as np
from PIL import Image
from scipy import ndimage
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.makedirs(os.path.join(R, "art/ui/cut"), exist_ok=True)
for k in sys.argv[1:]:
    im = np.asarray(Image.open(os.path.join(R, "art/ui", k + ".png")).convert("RGB")).astype(np.float32)
    r, g, b = im[..., 0], im[..., 1], im[..., 2]
    mag = np.clip(((r + b) / 2 - g - 60) / 80, 0, 1)            # 1 = 洋紅
    alpha = 1 - mag
    # 去溢色：半透明處把洋紅成分壓掉
    spill = np.minimum(r, b) - g
    fix = im.copy(); m = (spill > 0) & (alpha < 1)
    fix[..., 0][m] -= spill[m] * (1 - alpha[m]); fix[..., 2][m] -= spill[m] * (1 - alpha[m])
    solid = ndimage.binary_opening(alpha > 0.5, iterations=2)
    lab, n = ndimage.label(ndimage.binary_closing(solid, iterations=1 if k == "ui_tabs" else 6))
    objs = [(sl, i + 1) for i, sl in enumerate(ndimage.find_objects(lab)) if (sl[0].stop - sl[0].start) * (sl[1].stop - sl[1].start) > 4000]
    objs.sort(key=lambda o: (round(o[0][0].start / 80), o[0][1].start))
    rgba = np.dstack([np.clip(fix, 0, 255), alpha * 255]).astype(np.uint8)
    for j, (sl, lid) in enumerate(objs):
        a = rgba[sl].copy(); a[..., 3] = np.where(ndimage.binary_dilation(lab[sl] == lid, iterations=3), a[..., 3], 0)
        Image.fromarray(a).save(os.path.join(R, "art/ui/cut", f"{k}_{j}.png"))
    print(k, len(objs), "個零件")
