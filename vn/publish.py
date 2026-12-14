# -*- coding: utf-8 -*-
"""發布到 Larch 市集並報名第五屆（亞澤 12-06 授權第 1 版）。先 GET 確認活動還在收件，再 POST /publish；回應整包存 vn/publish_response.json。
說明取 docs/store.md、封面與截圖取 vn/store_media.json。金鑰 ~/.config/larch/key，只在記憶體裡。用法：python3 vn/publish.py"""
import json, os, urllib.request, urllib.error
V = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(V)
PID = "project-db1e0b7d-10f5-4a3c-b4b4-38af2c28cc09"; EVENT = "creator-challenge-2026-12"
KEY = open(os.path.expanduser("~/.config/larch/key")).read().strip()
ev = json.load(urllib.request.urlopen(urllib.request.Request(f"https://larch.ink/api/events/{EVENT}", headers={"User-Agent": "Mozilla/5.0"}), timeout=60))
assert ev["event"]["id"] == EVENT and ev["event"]["edition"] == 5 and ev["phase"] == "open", ("活動不在收件", ev["event"].get("id"), ev.get("phase"))
M = json.load(open(os.path.join(V, "store_media.json")))
# 版本號與更新說明取 CHANGELOG.md 最上面一節；送出前先整段印出來看
VERSION, NOTE = open(os.path.join(R, "CHANGELOG.md"), encoding="utf-8").read().split("\n## ")[1].split("\n", 1)
NOTE = NOTE.strip()
print(VERSION, NOTE, sep="\n")
body = {
    "title": "第一個上車的是我",
    "description": open(os.path.join(R, "docs/store.md"), encoding="utf-8").read().strip(),
    "coverUrl": M["cover-16x9.webp"]["url"],
    "screenshots": [M[k]["url"] for k in sorted(M) if k.startswith("shot")],
    "tags": ["搬家", "貓", "領養", "真實改編", "感人", "溫馨", "蠟筆", "完結"],
    "aiUsage": "heavy",
    "version": VERSION,
    "updateNote": NOTE,
    "eventId": EVENT,
}
assert len(body["screenshots"]) == 6 and len(body["tags"]) <= 8
req = urllib.request.Request(f"https://larch.ink/api/agent/projects/{PID}/publish", method="POST", data=json.dumps(body, ensure_ascii=False).encode(),
                             headers={"Authorization": "Bearer " + KEY, "Content-Type": "application/json", "User-Agent": "Mozilla/5.0"})
try:
    r = urllib.request.urlopen(req, timeout=300); out = json.loads(r.read())
except urllib.error.HTTPError as e:
    raise SystemExit(f"發布失敗 {e.code} {e.read()[:500].decode('utf-8', 'replace')}")
if isinstance(out.get("game", {}).get("project"), dict): out["game"]["project"] = {"id": out["game"]["project"].get("id"), "省略": "回應附帶整份專案，存檔時拿掉"}
json.dump({"request": body, "response": out}, open(os.path.join(V, "publish_response.json"), "w"), ensure_ascii=False, indent=1)
print(json.dumps(out, ensure_ascii=False)[:1500])
