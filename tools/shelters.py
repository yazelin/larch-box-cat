#!/usr/bin/env python3
"""全國公立動物收容所（動物之家）名單：直接抓農業部動物保護資訊網的官方頁面，寫成 site/data/shelters.json。
列表 https://animal.moa.gov.tw/Frontend/PublicShelter ，每一筆再讀它自己的 Detail 頁取名稱、地址、電話。
沒有公開電話的不放。用法：python3 tools/shelters.py（每頁隔 1 秒）"""
import datetime, html, json, os, re, time, urllib.request
BASE = "https://animal.moa.gov.tw"
LIST = BASE + "/Frontend/PublicShelter"
# 北到南（西部）→ 東部 → 離島
ORDER = ["基隆市", "臺北市", "新北市", "桃園市", "新竹市", "新竹縣", "苗栗縣", "臺中市", "彰化縣", "南投縣", "雲林縣",
         "嘉義市", "嘉義縣", "臺南市", "高雄市", "屏東縣", "宜蘭縣", "花蓮縣", "臺東縣", "澎湖縣", "金門縣", "連江縣"]

def get(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=60).read().decode("utf-8")

def text(s):
    s = re.sub(r"<script.*?</script>|<style.*?</style>", "", s, flags=re.S)
    t = html.unescape(re.sub(r"<[^>]+>", "\n", s))
    return re.sub(r"\n\s*\n+", "\n", re.sub(r"[ \t　]+", " ", t))

def phones(raw):
    """「02-87913254 、02-87913255」「037-320049(苗栗縣動物保護防疫所)；037-558228(動物保護教育園區)」「03-9602350 分機620」「(03)8421452」"""
    out = []
    for part in re.split(r"[、；;，,]", raw):
        part = part.strip()
        if not part: continue
        m = re.match(r"^\(?(0\d{1,3})\)?[- ]?(\d[\d-]{3,9}\d)(?:\s*分機\s*(\d+))?\s*(?:\((.+)\))?$", part)
        if not m: raise SystemExit(f"電話格式沒看過：{raw!r}")
        rest = m[2].replace("-", "")
        if not 7 <= len(m[1] + rest) <= 10: raise SystemExit(f"電話位數不對：{raw!r}")
        num = m[1] + rest
        disp = f"{m[1]}-{rest}" + (f" 分機 {m[3]}" if m[3] else "")
        out.append({"display": disp, "tel": num + ("," + m[3] if m[3] else ""), **({"label": m[4]} if m[4] else {})})
    return out

def main():
    lst = get(LIST)
    ids = sorted(set(re.findall(r"/Frontend/PublicShelter/Detail/(PS\d+)", lst)))
    rows, skipped = [], []
    for pid in ids:
        url = f"{BASE}/Frontend/PublicShelter/Detail/{pid}"
        t = text(get(url)); time.sleep(1)
        m = re.search(r":::\n([^\n]+)\n\s*地址：\s*\n?\s*([^\n]*)\n\s*電話：([^\n]*)", t)
        if not m: raise SystemExit(f"讀不到 {url}")
        name, addr, tel = m[1].strip(), m[2].strip(), m[3].strip()
        if not tel: skipped.append(name); continue
        county = next((c for c in ORDER if name.startswith(c)), None)
        if not county: raise SystemExit(f"認不出縣市：{name}")
        if re.match(r"^-?\d+\.\d+,\s*-?\d+\.\d+$", addr): addr = ""   # 官方頁只給座標（彰化），不放
        rows.append({"county": county, "name": name, "address": addr, "phones": phones(tel), "phone_raw": tel, "source": url})
    rows.sort(key=lambda r: (ORDER.index(r["county"]), r["source"]))
    listed = {r["county"] for r in rows}
    data = {"source": LIST, "checked": datetime.date.today().isoformat(),
            "note": "農業部動物保護資訊網「公立動物收容所列表」與各所詳細頁；地址、電話照官方頁抄錄，沒有公開電話的不放。",
            "no_listing": [c for c in ORDER if c not in listed], "skipped_no_phone": skipped, "shelters": rows}
    p = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "site/data/shelters.json")
    json.dump(data, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(len(rows), "筆；沒有列出：", data["no_listing"], "；沒電話：", skipped)

main()
