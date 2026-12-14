#!/usr/bin/env python3
"""產圖入口：一律走 .11 codex-image（排隊與呼叫用 ~/octaink/art/imgq.py，共用 ~/.cache/cg_jobs 鎖）。
用法：python3 tools/gen11.py "<提示詞>" <輸出.png> [參考圖 …] [--size 1536x1024]
成功旁邊存同名 .json（job、提示詞、參考圖）；失敗結束碼非 0，不重送、不改用別的管道。
~/octaink/art/gen11.py 的參考圖擋關只收 octaink 定錨庫的圖，所以本作自己呼叫（照 ~/larch-glitch-mana/tools/gen11.py）。"""
import argparse, base64, io, json, os, sys, time, urllib.request
sys.path.insert(0, os.path.expanduser("~/octaink/art")); import imgq as C
from PIL import Image

def ref(p):
    im = Image.open(p).convert("RGB"); im.thumbnail((1024, 1024))
    b = io.BytesIO(); im.save(b, "JPEG", quality=90); return base64.b64encode(b.getvalue()).decode()

ap = argparse.ArgumentParser()
ap.add_argument("prompt"); ap.add_argument("out"); ap.add_argument("refs", nargs="*"); ap.add_argument("--size", default="1536x1024")
a = ap.parse_intermixed_args()
body = {"prompt": a.prompt, "size": a.size, "quality": "high", "count": 1, "reference_images_base64": [ref(p) for p in a.refs]}
tag = C._queue()
try:
    job = C.call("POST", "/v1/images/jobs", body)["id"]; t0 = time.time()
    while True:
        time.sleep(15); st = C.call("GET", f"/v1/images/jobs/{job}")
        if st.get("status") == "succeeded":
            data = urllib.request.urlopen(st["images"][0]["url"], timeout=120).read()
            open(a.out, "wb").write(data)
            json.dump({"service": ".11 codex-image", "job": job, "prompt": a.prompt, "refs": [os.path.relpath(r) for r in a.refs], "size": a.size},
                      open(os.path.splitext(a.out)[0] + ".json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
            print(a.out, f"({int(time.time() - t0)}s)", flush=True); break
        if st.get("status") in ("failed", "error"):
            raise SystemExit(f"FAILED {st.get('error')}")
finally:
    C._done(tag)
