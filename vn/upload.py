# -*- coding: utf-8 -*-
"""把 vn/assets.json 用到的本機檔案（local/…）上傳到《帶我一起走》Larch 專案，網址記在 vn/media.json（鍵＝assets.json 的本機路徑）。
冪等：內容沒變（sha1 相同）就跳過。429 從 30 秒起加倍等待；每次成功停 5 秒。金鑰 ~/.config/larch/key，只在記憶體裡。
用法：python3 vn/upload.py && python3 vn/build.py --remote && python3 vn/push.py"""
import base64, hashlib, json, mimetypes, os, time, urllib.request, urllib.error
V = os.path.dirname(os.path.abspath(__file__))
PID = "project-db1e0b7d-10f5-4a3c-b4b4-38af2c28cc09"
KEY = open(os.path.expanduser("~/.config/larch/key")).read().strip()
DB = os.path.join(V, "media.json"); SH = os.path.join(V, "media_sha.json")
db = json.load(open(DB)) if os.path.exists(DB) else {}; sh = json.load(open(SH)) if os.path.exists(SH) else {}
A = json.load(open(os.path.join(V, "assets.json"), encoding="utf-8"))
done = 0
for v in sorted({v for v in A.values() if isinstance(v, str) and v.startswith("local/")}):
    src = os.path.realpath(os.path.join(V, v)); data = open(src, "rb").read(); sha = hashlib.sha1(data).hexdigest()
    if sh.get(v) == sha and v in db: continue
    mime = mimetypes.guess_type(src)[0] or ("audio/mpeg" if src.endswith(".mp3") else "image/webp")
    body = json.dumps({"name": os.path.basename(src), "mimeType": mime, "base64": base64.b64encode(data).decode()}).encode()
    wait = 30
    while True:
        try:
            req = urllib.request.Request(f"https://larch.ink/api/agent/projects/{PID}/media", method="POST", data=body,
                                         headers={"Authorization": "Bearer " + KEY, "Content-Type": "application/json", "User-Agent": "Mozilla/5.0"})
            a = json.load(urllib.request.urlopen(req, timeout=300))["asset"]
            db[v] = a["url"]; sh[v] = sha
            json.dump(db, open(DB, "w"), ensure_ascii=False, indent=1); json.dump(sh, open(SH, "w"), indent=1)
            done += 1; print(done, v, flush=True); time.sleep(5); break
        except urllib.error.HTTPError as e:
            if e.code == 429: time.sleep(wait); wait = min(wait * 2, 600); continue
            raise SystemExit(f"失敗 {v} {e.code} {e.read()[:200]}")
print("完成，本次上傳", done, "，總計", len(db), flush=True)
