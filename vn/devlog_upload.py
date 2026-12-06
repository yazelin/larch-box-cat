"""開發日誌用圖上傳到 Larch（POST /api/agent/devlogs/images，不進專案媒體庫）。
review/devlog/web/*.webp → 網址存 vn/devlog_media.json；已傳過、內容沒變的跳過。
金鑰 ~/.config/larch/key，只在記憶體裡。用法：python3 vn/devlog_upload.py"""
import base64, glob, hashlib, json, os, time, urllib.request, urllib.error
KEY = open(os.path.expanduser("~/.config/larch/key")).read().strip()
DB = "vn/devlog_media.json"
db = json.load(open(DB)) if os.path.exists(DB) else {}
for p in sorted(glob.glob("review/devlog/web/*.webp")):
    name = os.path.basename(p); raw = open(p, "rb").read(); sha = hashlib.sha256(raw).hexdigest()[:16]
    if db.get(name, {}).get("sha") == sha: continue
    body = json.dumps({"name": "box-cat-devlog-" + name, "mimeType": "image/webp", "base64": base64.b64encode(raw).decode()}).encode()
    req = urllib.request.Request("https://larch.ink/api/agent/devlogs/images", method="POST", data=body,
                                 headers={"Authorization": "Bearer " + KEY, "Content-Type": "application/json", "User-Agent": "Mozilla/5.0"})
    try:
        r = json.load(urllib.request.urlopen(req, timeout=300))
    except urllib.error.HTTPError as e:
        raise SystemExit(f"{name}: HTTP {e.code} {e.read()[:300]!r}")
    db[name] = {"url": r["url"], "sha": sha}
    json.dump(db, open(DB, "w"), ensure_ascii=False, indent=1); print(name, r["url"], flush=True); time.sleep(5)
print(len(db), "張")
