# -*- coding: utf-8 -*-
"""商店封面與截圖（art/store/*.webp）上傳到 Larch 媒體庫，網址記在 vn/store_media.json。冪等（sha1 相同跳過）；每筆隔 12 秒，429 照 Retry-After 再等。
金鑰 ~/.config/larch/key，只在記憶體裡。用法：python3 vn/store_upload.py"""
import base64, glob, hashlib, json, os, time, urllib.request, urllib.error
V = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(V)
PID = "project-db1e0b7d-10f5-4a3c-b4b4-38af2c28cc09"
KEY = open(os.path.expanduser("~/.config/larch/key")).read().strip()
DB = os.path.join(V, "store_media.json"); db = json.load(open(DB)) if os.path.exists(DB) else {}
for src in sorted(glob.glob(os.path.join(R, "art/store/*.webp"))):
    name = os.path.basename(src); data = open(src, "rb").read(); sha = hashlib.sha1(data).hexdigest()
    if db.get(name, {}).get("sha") == sha: continue
    body = json.dumps({"name": "store_" + name, "mimeType": "image/webp", "base64": base64.b64encode(data).decode()}).encode()
    while True:
        try:
            req = urllib.request.Request(f"https://larch.ink/api/agent/projects/{PID}/media", method="POST", data=body,
                                         headers={"Authorization": "Bearer " + KEY, "Content-Type": "application/json", "User-Agent": "Mozilla/5.0"})
            db[name] = {"url": json.load(urllib.request.urlopen(req, timeout=300))["asset"]["url"], "sha": sha}
            json.dump(db, open(DB, "w"), ensure_ascii=False, indent=1); print(name, db[name]["url"], flush=True); time.sleep(12); break
        except urllib.error.HTTPError as e:
            if e.code == 429: time.sleep(int(e.headers.get("Retry-After") or 6) + 6); continue
            raise SystemExit(f"失敗 {name} {e.code} {e.read()[:200]}")
print("完成", len(db), "張")
