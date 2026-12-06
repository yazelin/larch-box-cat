#!/usr/bin/env python3
"""從 Freesound 搜尋並下載試聽檔（preview-hq-mp3）到 audio/sfx_raw/，出處寫進 audio/sfx_raw/sources.json。
  python3 tools/freesound_fetch.py "<關鍵字>" [--n 8] [--min 3] [--max 40] [--by]
只收授權欄寫 CC0 的錄音；加 --by 也收 CC-BY（要署名）。金鑰讀 ~/.config/freesound.env（FREESOUND_API_KEY），不寫進任何檔案。"""
import argparse, json, os, urllib.parse, urllib.request
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(R, "audio/sfx_raw"); os.makedirs(RAW, exist_ok=True)
KEY = [l.split("=", 1)[1].strip() for l in open(os.path.expanduser("~/.config/freesound.env")) if l.startswith("FREESOUND_API_KEY")][0]
ap = argparse.ArgumentParser(); ap.add_argument("q"); ap.add_argument("--n", type=int, default=8)
ap.add_argument("--min", type=float, default=3); ap.add_argument("--max", type=float, default=40); ap.add_argument("--by", action="store_true")
a = ap.parse_args()
lic = '(license:"Creative Commons 0" OR license:"Attribution")' if a.by else 'license:"Creative Commons 0"'
qs = urllib.parse.urlencode({"query": a.q, "filter": f"{lic} duration:[{a.min} TO {a.max}]", "sort": "rating_desc", "page_size": a.n,
                             "fields": "id,name,username,license,url,duration,previews,description,avg_rating,num_downloads", "token": KEY})
res = json.load(urllib.request.urlopen("https://freesound.org/apiv2/search/text/?" + qs, timeout=30))["results"]
sp = os.path.join(RAW, "sources.json"); S = json.load(open(sp)) if os.path.exists(sp) else {}
for r in res:
    f = os.path.join(RAW, f"fs{r['id']}.mp3")
    if not os.path.exists(f): urllib.request.urlretrieve(r["previews"]["preview-hq-mp3"], f)
    S[str(r["id"])] = {"name": r["name"], "author": r["username"], "license": r["license"], "page": r["url"], "duration": r["duration"],
                       "file": os.path.basename(f), "desc": (r.get("description") or "")[:300], "rating": r.get("avg_rating"), "downloads": r.get("num_downloads")}
    print(r["id"], f"{r['duration']:.1f}s", "CC0" if "zero" in r["license"] else "CC-BY", r["username"], "|", r["name"])
json.dump(S, open(sp, "w"), ensure_ascii=False, indent=1)
