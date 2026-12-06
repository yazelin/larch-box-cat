# -*- coding: utf-8 -*-
"""把 vn/project_remote.json 推上《第一個上車的是我》Larch 專案（不發布）。照茶語 larch_push/push.py 的做法：
1. 擋關：vn/project_remote.json（雲端網址版，vn/build.py --remote 產）不能還有本機路徑（local/）
2. GET 專案（拿 ETag），保留雲端的 media 清單，換上本機的 settings、characters、variables、空白板，PUT 一次
3. 逐張白板 PUT nodes/edges，回讀核對卡片數、連線數；對不上就停
金鑰 ~/.config/larch/key，只在記憶體裡。用法：python3 vn/push.py"""
import json, os, re, sys, time, urllib.request, urllib.error
V = os.path.dirname(os.path.abspath(__file__))
PID = "project-db1e0b7d-10f5-4a3c-b4b4-38af2c28cc09"; API = "https://larch.ink/api/agent"
KEY = open(os.path.expanduser("~/.config/larch/key")).read().strip()
def call(method, path, body=None, etag=None):
    h = {"Authorization": "Bearer " + KEY, "Content-Type": "application/json", "User-Agent": "Mozilla/5.0"}
    if etag: h["If-Match"] = etag
    for t in range(8):
        try:
            r = urllib.request.urlopen(urllib.request.Request(API + path, method=method, headers=h,
                data=json.dumps(body, ensure_ascii=False).encode() if body is not None else None), timeout=300)
            return json.loads(r.read() or b"{}"), r.headers.get("ETag")
        except urllib.error.HTTPError as ex:
            msg = ex.read().decode()[:400]
            if ex.code in (429, 502, 503) and t < 7:
                print(f"  {method} {path} → {ex.code}，等一下重試", flush=True); time.sleep(90 if ex.code == 429 else 15); continue
            raise SystemExit(f"{method} {path} → {ex.code} {msg}")

src = open(os.path.join(V, "project_remote.json"), encoding="utf-8").read()   # vn/build.py --remote 產的雲端網址版
left = sorted(set(re.findall(r'"local/[^"]+"', src)))
if left: raise SystemExit(f"還有 {len(left)} 個本機路徑沒換成雲端網址，例如 {left[:3]}；先跑 vn/upload.py、vn/build.py --remote")
P = json.loads(src)

proj, etag = call("GET", f"/projects/{PID}")
p = proj.get("project", proj)
p["name"] = P["name"]; p["description"] = "一隻被搬家留下的橘貓，從一個紙箱搬到另一個紙箱。改編自幾則真實的新聞。"
p["languages"] = P["languages"]; p["locale"] = P.get("locale", "zh-Hant")
p["settings"] = {**(p.get("settings") or {}), **P["settings"]}
p["characters"] = P["characters"]; p["variables"] = P["variables"]
p["boards"] = [{"id": b["id"], "kind": b.get("kind", "story"), "mode": b.get("mode", "story"), "name": b["name"], "description": "", "nodes": [], "edges": []} for b in P["boards"]]
p["boardOrder"] = [b["id"] for b in P["boards"]]; p["startBoardId"] = P["boards"][0]["id"]; p["activeBoardId"] = P["boards"][0]["id"]
_, etag = call("PUT", f"/projects/{PID}", {"project": p}, etag)
print("專案設定、角色、變數、空白板已寫入；媒體保留", len(p.get("media", [])), flush=True)
for b in P["boards"]:
    _, etag = call("GET", f"/projects/{PID}")
    call("PUT", f"/projects/{PID}/boards/{b['id']}", {"name": b["name"], "nodes": b["nodes"], "edges": b["edges"], "summary": f"{b['name']}（組裝）"}, etag)
    back, _ = call("GET", f"/projects/{PID}/boards/{b['id']}")
    bb = back.get("board", back)
    ok = len(bb.get("nodes", [])) == len(b["nodes"]) and len(bb.get("edges", [])) == len(b["edges"])
    print(f"  {b['id']}：卡 {len(bb.get('nodes', []))}/{len(b['nodes'])}　線 {len(bb.get('edges', []))}/{len(b['edges'])}　{'OK' if ok else '對不上'}", flush=True)
    if not ok: raise SystemExit("回讀對不上，停下")
    time.sleep(60)
print("完成（沒有發布）", flush=True)
