#!/usr/bin/env python3
"""產公開站：python3 site/build.py [--play 遊玩網址] [--site 站台網址] → site/dist/（不 push，推上公開 repo 要亞澤點頭）
頁面：index.html（作品介紹）、end.html（Larch 片尾卡內嵌的片尾頁）、story/*.html（完整劇情，照幕分頁）、making.html（製作手記）、sources.html（真實來源）。
來源表從 docs/sources.md 取（「音效出處」段另成一張表）；圖用 art/web 的 WebP（已是 1280 寬 ≤200 KB），art/test 的試畫轉 1200 寬 WebP。
產完擋內部主機、本機路徑、金鑰字樣。"""
import argparse, html, json, os, re, shutil
from PIL import Image
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
S, D = os.path.join(R, "site"), os.path.join(R, "site/dist")
ap = argparse.ArgumentParser()
ap.add_argument("--play", default="https://yazelin-box-cat.larch.games")
ap.add_argument("--site", default="https://yazelin.github.io/larch-box-cat/")
args = ap.parse_args()
os.makedirs(os.path.join(D, "img"), exist_ok=True)

def table_rows(section_pred, ncol):
    rows, sec = [], ""
    for line in open(os.path.join(R, "docs/sources.md"), encoding="utf-8"):
        if line.startswith("## "): sec = line[3:].strip(); continue
        if line.startswith("# "): sec = ""
        c = [x.strip() for x in line.strip().strip("|").split("|")]
        if section_pred(sec) and len(c) == ncol and any(x.startswith("http") for x in c): rows.append(c)
    return rows

def sources_table():
    rows = table_rows(lambda s: s == "", 4)
    return "<table>" + "".join(f'<tr><th>{html.escape(c[0])}</th><td>{html.escape(c[1])}<br><a href="{c[2]}" target="_blank" rel="noopener">{html.escape(c[2])}</a></td></tr>' for c in rows) + "</table>", len(rows)

def sfx_section():
    """docs/sources.md「## 音效出處」：| 用在哪裡 | 聲音 | 作者 | 授權 | 網址 |"""
    rows = table_rows(lambda s: s.startswith("音效出處"), 5)
    if not rows: return "", 0
    t = "".join(f'<tr><th>{html.escape(c[0])}</th><td>{html.escape(c[1])}，{html.escape(c[2])}，{html.escape(c[3])}<br><a href="{c[4]}" target="_blank" rel="noopener">{html.escape(c[4])}</a></td></tr>' for c in rows)
    return f'<div class="card"><h2>音效出處</h2><p class="small">貓叫、呼嚕、收容所、打雷、腳步、敲門和心跳的聲音都是真實錄音（Freesound，CC0 公眾領域），剪輯、調整音量與淡入淡出後使用。</p><table>{t}</table></div>', len(rows)

SRC_T, n_src = sources_table()
SFX_T, n_sfx = sfx_section()
FOOTER = open(os.path.join(S, "_footer.html"), encoding="utf-8").read()

# ---- 各縣市動物之家電話（site/data/shelters.json，tools/shelters.py 從農業部官方頁抓）----
SHEL = json.load(open(os.path.join(S, "data/shelters.json"), encoding="utf-8"))
def shelters_html():
    by = {}
    for r in SHEL["shelters"]: by.setdefault(r["county"], []).append(r)
    cards = []
    for county, rows in by.items():
        items = []
        for r in rows:
            tels = "、".join(f'<a href="tel:{p["tel"]}">{html.escape(p["display"])}</a>' + (f'<span class="lab">（{html.escape(p["label"])}）</span>' if p.get("label") else "") for p in r["phones"])
            addr = f'<br><span class="addr">{html.escape(r["address"])}</span>' if r["address"] else ""
            items.append(f'<li><b>{html.escape(r["name"])}</b><br>{tels}{addr}</li>')
        cards.append(f'<div class="county"><h3>{html.escape(county)}</h3><ul>{"".join(items)}</ul></div>')
    miss = "、".join(SHEL["no_listing"])
    y, m, d = SHEL["checked"].split("-")
    note = (f'<p class="small">名單、地址和電話照<a href="{SHEL["source"]}" target="_blank" rel="noopener">農業部動物保護資訊網「公立動物收容所列表」</a>抄錄，'
            f'{int(y)} 年 {int(m)} 月 {int(d)} 日查核，共 {len(SHEL["shelters"])} 處。' + (f'{miss}在這份名單上目前沒有列出收容所。' if miss else "") +
            '電話和開放時間可能會變，出發前先打電話問。</p>')
    return f'<div class="shelters">{"".join(cards)}</div>{note}'
SHEL_T = shelters_html()
HOTLINE = '<p class="hotline">看到被丟下的動物，打 <a href="tel:1959">1959</a> 動物保護專線</p>'

def fill(src):
    return (src.replace("{{SHELTERS}}", SHEL_T).replace("{{HOTLINE}}", HOTLINE).replace("{{SOURCES_TABLE}}", SRC_T).replace("{{SFX_SECTION}}", SFX_T).replace("{{FOOTER}}", FOOTER)
               .replace("{{PLAY_URL}}", args.play).replace("{{SITE_URL}}", args.site))

def image(name):
    out = os.path.join(D, "img", name + ".webp")
    web = os.path.join(R, "art/web", name + ".webp")
    if os.path.exists(web): shutil.copyfile(web, out); return
    p = os.path.join(R, "art/test", name + ".png")
    if not os.path.exists(p): raise SystemExit(f"找不到圖：{name}")
    im = Image.open(p).convert("RGB"); im.thumbnail((1200, 1200)); im.save(out, "WEBP", quality=80, method=6)

BLOCK = [r"localhost", r"127\.0\.0\.1", r"192\.168\.", r"/home/", r"\.ddns\.net", r"API_KEY", r"GEMINI", r"cg_jobs", r"\{\{"]
def write(rel, text):
    bad = [b for b in BLOCK if re.search(b, text)]
    if bad: raise SystemExit(f"擋下 {rel}：{bad}")
    for name in set(re.findall(r'img/([\w]+)\.webp', text)): image(name)
    p = os.path.join(D, rel); os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, "w", encoding="utf-8").write(text)

os.makedirs(os.path.join(D, "data"), exist_ok=True)
shutil.copyfile(os.path.join(S, "data/shelters.json"), os.path.join(D, "data/shelters.json"))
for page in ("index", "end"):
    write(page + ".html", fill(open(os.path.join(S, page + ".src.html"), encoding="utf-8").read()))

# ---- 完整劇情：照幕分頁 ----
INDEX = open(os.path.join(S, "index.src.html"), encoding="utf-8").read()
STYLE = re.search(r"<style>.*?</style>", INDEX, re.S).group(0)
ACTS = [("a", "第一幕　舊家", "A"), ("b", "第二幕　空屋", "B"), ("c", "第三幕　收容所", "C"), ("d", "第四幕　被選中", "D"),
        ("e", "第五幕　新家的第一個星期", "E"), ("f", "第六幕　一年後，又搬家了", "F"), ("x", "If Bad End　如果那天早上", "X"), ("end", "片尾", "END")]
NAMES = {"小芽": "小芽", "媽媽": "小芽的媽媽", "爸爸": "小芽的爸爸", "阿嬤": "阿嬤", "志工": "早上來的人", "來看貓的人": "來看貓的人", "新主人": "蹲很久的人"}
PROMPTS = {"box": "箱子開著，裡面空空的。", "trust": "那隻手就在箱子旁邊。", "hide": "雷又響了。", "dark": "好黑。"}

def scenes():
    out, cur = [], None
    for raw in open(os.path.join(R, "script/script.md"), encoding="utf-8"):
        t = raw.strip()
        m = re.match(r"^## ([A-Z][0-9A-Za-z]*)\s+(.+)$", t)
        if m: cur = {"id": m[1], "title": m[2], "items": []}; out.append(cur); continue
        if cur is None or not t or t.startswith("<!--") or t.startswith("# "): continue
        m = re.match(r"^\[(\w+):(.*)\]$", t)
        if m:
            if m[1] == "cg": cur["items"].append(("cg", m[2].strip()))
            elif m[1] == "choice": cur["items"].append(("choice", re.sub(r"\d+$", "", m[2].strip()), []))
            continue
        m = re.match(r"^- (.+?) -> (\S+)$", t)
        if m: cur["items"][-1][2].append(m[1]); continue
        m = re.match(r"^(" + "|".join(NAMES) + r")：(.+)$", t)
        cur["items"].append(("say", NAMES[m[1]], m[2]) if m else ("line", t))
    return out

TOP = ('<div class="top"><b><a href="{r}index.html" style="color:inherit;text-decoration:none">第一個上車的是我</a></b><nav>'
       '<a href="{r}story/a.html">完整劇情</a><a href="{r}index.html#shelters">動物之家電話</a><a href="{r}making.html">製作手記</a><a href="{r}sources.html">真實來源</a>'
       '<a href="{r}index.html#adopt">想幫忙的話</a><a href="{{{{PLAY_URL}}}}">到 Larch 玩</a></nav></div>')
EXTRA = ("<style>.scene{margin:34px 0}.scene h3{font-size:19px;margin:0 0 6px;color:var(--brown)}.scene p{margin:4px 0}"
         ".say b{color:var(--orange);font-weight:700}.choice{border:2px dashed var(--orange);border-radius:12px;padding:8px 14px;margin:12px 0}"
         ".pager{display:flex;justify-content:space-between;gap:12px;margin:48px 0 0}.pager a{font-weight:700}"
         ".acts{display:flex;flex-wrap:wrap;gap:8px 16px;margin:8px 0 0;font-size:15px}.acts a[aria-current]{color:var(--ink);font-weight:700;text-decoration:none}"
         ".card{margin:22px 0}.card h2{font-size:22px}.small{color:var(--muted);font-size:14px}</style>")

def page(title, body, rel):
    return fill(f'<!DOCTYPE html>\n<html lang="zh-Hant">\n<head>\n<meta charset="utf-8">\n<meta name="viewport" content="width=device-width,initial-scale=1">\n'
                f"<title>{html.escape(title)}｜第一個上車的是我</title>\n{STYLE}\n{EXTRA}\n</head>\n<body>\n{TOP.format(r=rel)}\n<main class=\"w\">{body}</main>\n{{{{FOOTER}}}}\n</body>\n</html>\n")

SC = scenes()
for k, (slug, name, pre) in enumerate(ACTS):
    acts_nav = '<p class="acts">' + "".join(f'<a href="{s2}.html"' + (' aria-current="page"' if s2 == slug else "") + f">{html.escape(n2)}</a>" for s2, n2, _ in ACTS) + "</p>"
    body = [f"<section><h2>{html.escape(name)}</h2>{acts_nav}"]
    for sc in SC:
        if not (sc["id"] == pre if pre == "END" else (sc["id"].startswith(pre) and sc["id"] != "END")): continue
        body.append(f'<div class="scene"><h3>{html.escape(sc["title"])}</h3>')
        for it in sc["items"]:
            if it[0] == "cg": body.append(f'<figure><img src="../img/{it[1]}.webp" alt="" loading="lazy"></figure>')
            elif it[0] == "say": body.append(f'<p class="say"><b>{html.escape(it[1])}：</b>{html.escape(it[2])}</p>')
            elif it[0] == "line": body.append(f"<p>{html.escape(it[1])}</p>")
            elif it[0] == "choice":
                opts = "、".join(f"「{html.escape(o)}」" for o in it[2])
                body.append(f'<div class="choice"><p>{html.escape(PROMPTS[it[1]])}</p><p class="small">玩家在這裡選：{opts}</p></div>')
        body.append("</div>")
    prev = f'<a href="{ACTS[k-1][0]}.html">← {html.escape(ACTS[k-1][1])}</a>' if k else '<a href="../index.html">← 作品介紹</a>'
    nxt = f'<a href="{ACTS[k+1][0]}.html">{html.escape(ACTS[k+1][1])} →</a>' if k + 1 < len(ACTS) else '<a href="../making.html">製作手記 →</a>'
    body.append(f'<p class="note small">第三幕的「縮回去」和「聞一下」兩邊都照劇本順序列出；實際玩的時候只會走到你選的那一邊。</p>' if slug == "c" else "")
    body.append('<p class="note small">這一頁是 1.1 版加的 If Bad End，在第六幕最後的全黑畫面選「如果那天早上……」才會走到。裡面有結局，建議玩過再看。</p>' if slug == "x" else "")
    body.append(f'<nav class="pager">{prev}{nxt}</nav></section>')
    write(f"story/{slug}.html", page(name, "".join(body), "../"))

# ---- 製作手記、真實來源 ----
for name, title in (("making", "製作手記"), ("sources", "真實來源")):
    src = open(os.path.join(S, name + ".src.html"), encoding="utf-8").read()
    write(name + ".html", page(title, src, ""))
print("site/dist：index、end、story/a～end、making、sources；", n_src, "筆來源、", n_sfx, "筆音效出處、", len(os.listdir(os.path.join(D, "img"))), "張圖")
