#!/usr/bin/env python3
"""把 script/script.md 編成 Larch 專案 JSON。用法：python3 vn/build.py [--remote]
讀 vn/assets.json（鍵 cg/<id>、bgm/<key>、sfx/<key>；值為本機相對路徑或 https 網址）。
本機版輸出 vn/project.json；--remote 時讀 vn/media.json 把本機路徑換成雲端網址，輸出 vn/project_remote.json。
--remote --cdn 再用 vn/cdn.json 把 CG、配樂、音效換成 jsDelivr 網址（介面零件的網址在別處組，仍走 Larch 媒體庫）。
相同輸入產生相同輸出（沒有時間戳、沒有亂數）。格式見 docs/script-format.md。"""
import json, os, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
V = ROOT / "vn"
TITLE = "第一個上車的是我"
DESC = "一隻被搬家留下的橘貓，從一個紙箱，搬到另一個紙箱。改編自幾則真實的新聞。"
NAMES = {"小芽": "小芽", "媽媽": "小芽的媽媽", "爸爸": "小芽的爸爸", "阿嬤": "阿嬤", "志工": "早上來的人", "來看貓的人": "來看貓的人", "新主人": "蹲很久的人"}
CHAR_IDS = {"小芽": "xiaoya", "媽媽": "mom", "爸爸": "dad", "阿嬤": "grandma", "志工": "volunteer", "來看貓的人": "visitor", "新主人": "adopter"}
PROMPTS = {"box": "箱子開著，裡面空空的。", "trust": "那隻手就在箱子旁邊。", "hide": "雷又響了。"}
VARS = ("trust", "shy")
SITE_REMOTE = "https://yazelin.github.io/larch-box-cat/"   # 公開站正式網址（GitHub Pages），上線前 iframe 讀不到，殼會顯示退路
SITE_LOCAL = "http://127.0.0.1:5190/"                      # 本機驗證：site/dist 用 python3 -m http.server 5190 起站
SITE = SITE_LOCAL
A_CSS = None  # CSS 部位（choices、menu）用的素材表：--cdn 時仍是 Larch 媒體庫網址，因為 CSS 部位的 url() 只認 R2／larch.ink（見 ~/larch-vn-skill/interface-skills.md）


def site_shell(page):
    """片尾 miniGame 卡的殼：全螢幕 iframe 嵌公開站的片尾頁；底部固定「結束」鈕送 larch:complete。
    6 秒內沒收到內嵌頁的 boxcat:ready（網站還沒上線、被擋、斷網），就在卡片上顯示一句話和連結當退路。"""
    url = SITE + page + ".html"
    return ('<!doctype html><html lang="zh-Hant"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            '<style>html,body{margin:0;height:100%;background:#fbf7ef;font-family:"Iansui","芫荽","Noto Sans TC",system-ui,sans-serif;color:#3b2a1e}'
            'iframe{position:fixed;inset:0;width:100%;height:100%;border:0;display:block}'
            '.bar{position:fixed;left:0;right:0;bottom:0;height:64px;display:flex;align-items:center;justify-content:center;'
            'background:linear-gradient(transparent,rgba(251,247,239,.96) 40%)}'
            '.bar button{font:inherit;font-size:20px;font-weight:700;padding:8px 34px;border:3px solid #e07a1f;border-radius:24px 30px 22px 28px;'
            'background:#f9f9f9;color:#3b2a1e;cursor:pointer;box-shadow:2px 3px 0 rgba(138,90,43,.28)}'
            '.bar button:focus-visible{outline:3px solid #ffd34d;outline-offset:3px}'
            '.fb{position:fixed;inset:0 0 64px;display:none;align-items:center;justify-content:center;padding:24px;text-align:center;font-size:20px;line-height:1.9}'
            '.fb.on{display:flex}.fb a{color:#8a5a2b}</style>'
            f'<iframe src="{url}" title="片尾：真實數字、怎麼幫忙、來源"></iframe>'
            f'<div class="fb" id="fb"><p>獻給土城那隻，沒能等到新家的貓。<br>認養、捐物資和這個故事的來源，都整理在作品網站：<br>'
            f'<a href="{SITE}" target="_blank" rel="noopener">{SITE}</a></p></div>'
            '<div class="bar"><button type="button" id="end">結束</button></div>'
            "<script>var done=false,ok=false;"
            "addEventListener('message',function(e){if(e.data&&e.data.type==='boxcat:ready'){ok=true;document.getElementById('fb').classList.remove('on');}});"
            "setTimeout(function(){if(!ok){document.querySelector('iframe').style.visibility='hidden';document.getElementById('fb').classList.add('on');}},6000);"
            "document.getElementById('end').addEventListener('click',function(){if(done)return;done=true;parent.postMessage({type:'larch:complete'},'*');});"
            "parent.postMessage({type:'larch:ready'},'*');</script></html>")

SCENE = re.compile(r"^## ([A-Z][0-9A-Za-z]*)\s+(.+)$")
TAG = re.compile(r"^\[(\w+):(.*)\]$")
OPT = re.compile(r"^- (.+?) -> (\S+)$")
SAY = re.compile(r"^(" + "|".join(NAMES) + r")：(.+)$")
COND = re.compile(r"^(\w+)>=(\d+)\s*->\s*(\S+)$")


def parse(path):
    scenes = []
    for n, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        s = raw.strip()
        if not s or s.startswith("<!--") or s.startswith("# "):
            continue
        m = SCENE.match(s)
        if m:
            scenes.append({"id": m[1], "title": m[2], "items": []}); continue
        items = scenes[-1]["items"]
        m = TAG.match(s)
        if m:
            k, v = m[1], m[2].strip()
            if k == "choice":
                items.append(("choice", v, []))
            elif k == "if":
                c = COND.match(v)
                if not c: raise SystemExit(f"{n}: 看不懂的條件 {v}")
                items.append(("if", c[1], int(c[2]), c[3]))
            elif k == "set":
                var, _, num = v.partition("+")
                items.append(("set", var.strip(), int(num or 1)))
            elif k == "look":
                items.append(("look",))
            elif k == "site":
                items.append(("site", v))
            elif k == "pause":
                items.append(("pause", int(v)))
            elif k in ("cg", "bgm", "sfx", "goto"):
                items.append((k, v))
            else:
                raise SystemExit(f"{n}: 不認得的標記 {k}")
            continue
        m = OPT.match(s)
        if m:
            items[-1][2].append((m[1], m[2])); continue
        m = SAY.match(s)
        items.append(("line", m[1] if m else None, m[2] if m else s, n))
    return scenes


def compile_project(scenes, A):
    nodes, edges = [], []
    first, cur_cg, pend = {}, "", {"bgm": None, "sfx": None, "set": [], "trans": None}
    tails = []          # 上一張卡等著接到「下一張」的出口：[(card_id, handle)]
    pending_if = []     # 等著接到目標場的條件：[(card_id, var, n, target)]
    gotos = []          # [(card_id, handle, target)]

    def edge(src, dst, handle=None, cond=None):
        e = {"id": f"e-{src}-{dst}-{len(edges):03d}", "source": src, "target": dst}
        if handle: e["sourceHandle"] = handle
        if cond: e["data"] = {"condition": cond}
        edges.append(e)

    def add(card_id, data):
        nonlocal tails
        nodes.append({"id": card_id, "type": "story", "position": {"x": 0, "y": 0}, "data": data})
        for src, h in tails:
            edge(src, card_id, h)
        tails = []

    for sc in scenes:
        seq = 0
        for it in sc["items"]:
            k = it[0]
            if k == "cg":
                cur_cg = A.get(f"cg/{it[1]}", "")
            elif k in ("bgm", "sfx"):
                pend[k] = A.get(f"{k}/{it[1]}", "")
            elif k == "set":
                pend["set"].append({"kind": "add", "variable": it[1], "value": it[2]})
            elif k == "if":
                src = nodes[-1]["id"]
                if not tails or tails[0][0] != src:
                    raise SystemExit(f"{sc['id']}：[if] 前面沒有卡")
                pending_if.append((src, it[1], it[2], it[3]))
            elif k == "goto":
                for src, h in tails:
                    gotos.append((src, h, it[1]))
                tails = []
            elif k == "look":
                # 只看圖的一頁：場景卡＋narrationGradient false，整頁不顯示對話框（有字的 CG 先讓人完整看一次）
                seq += 1; cid = f"{sc['id']}-{seq:03d}"
                add(cid, {"type": "scene", "title": f"{sc['id']} {sc['title']}", "background": cur_cg,
                          "narrationGradient": False, "stage": {"actors": []}, "characterLayers": []})
                first.setdefault(sc["id"], cid); tails = [(cid, None)]
            elif k == "pause":
                # 無字停頓頁。對話卡直接用慢淡出轉場接無字場景卡，轉場中連點會卡在半暗的畫面（雲端 800ms 也卡，2026-12-06 實測），
                # 所以先接一張同背景、不轉場、50ms 自己走的無字橋接卡，再從橋接卡淡出 1.5 秒進停頓頁（轉場時畫面上沒有對話框可點）。
                seq += 1; bid = f"{sc['id']}-{seq:03d}"
                add(bid, {"type": "scene", "title": f"{sc['id']} 停頓前", "background": nodes[-1]["data"].get("background", cur_cg),
                          "narrationGradient": False, "transition": "none",
                          "autoAdvance": {"enabled": True, "mode": "delay", "delayMs": 50, "uninterruptible": True},
                          "stage": {"actors": []}, "characterLayers": []})
                tails = [(bid, None)]
                seq += 1; cid = f"{sc['id']}-{seq:03d}"
                add(cid, {"type": "scene", "title": f"{sc['id']} 停頓", "background": cur_cg, "narrationGradient": False,
                          "transition": "fade", "transitionMs": 1500, "bgmAction": "fadeOut", "bgmFadeOutMs": 1500,
                          "autoAdvance": {"enabled": True, "mode": "delay", "delayMs": it[1], "uninterruptible": True},
                          "stage": {"actors": []}, "characterLayers": []})
                first.setdefault(sc["id"], bid); tails = [(cid, None)]; pend["trans"] = 2000
            elif k == "site":
                seq += 1; cid = f"{sc['id']}-{seq:03d}"
                add(cid, {"type": "miniGame", "title": f"{sc['id']} 片尾資訊", "miniGameHtml": site_shell(it[1]),
                          "miniGamePresentation": "fullscreen", "miniGameSkippable": False,
                          "miniGameFrame": {"showButton": False, "showTitle": False}, "miniGameReadVars": [], "miniGameWriteVars": [],
                          "miniGameNote": f"薄殼而已，內容在 {SITE}{it[1]}.html", "background": cur_cg, "voiceMode": "off",
                          "stage": {"actors": []}, "characterLayers": []})
                first.setdefault(sc["id"], cid); tails = [(cid, None)]
            elif k == "choice":
                seq += 1; cid = f"{sc['id']}-{seq:03d}"
                key = re.sub(r"\d+$", "", it[1])
                data = {"type": "choice", "title": f"{sc['id']} {sc['title']}", "text": PROMPTS[key],
                        "speaker": "我", "characterId": "character-me",
                        "choices": [t for t, _ in it[2]], "choiceMode": "branch", "choicePlacement": "center",
                        "choiceConditions": [None] * len(it[2]), "choiceLinks": [None] * len(it[2]),
                        "background": cur_cg, "stage": {"actors": []}, "characterLayers": []}
                add(cid, data); first.setdefault(sc["id"], cid)
                for i, (_, target) in enumerate(it[2]):
                    gotos.append((cid, f"choice-{i}", target))
                tails = []
            elif k == "line":
                _, who, text, ln = it
                seq += 1; cid = f"{sc['id']}-{seq:03d}"
                speaker = NAMES[who] if who else "我"
                line = {"id": "l0", "speaker": speaker, "characterId": f"character-{CHAR_IDS[who] if who else 'me'}",
                        "text": text, "narration": who is None, "background": cur_cg, "stage": {"actors": []}}
                data = {"type": "dialogue", "title": f"{sc['id']} {sc['title']}", **{x: y for x, y in line.items() if x != "id"},
                        "dialogueLines": [line], "characterLayers": [], "source": {"file": "script/script.md", "line": ln}}
                if pend["bgm"]:
                    # 不設 bgmVolume／sfxVolume：音量只靠音檔（tools/sfx_final.py 的響度標準照 Larch 預設播放音量算），12-06 亞澤
                    data["bgm"] = line["bgm"] = pend["bgm"]; data["bgmLoop"] = True
                if pend["sfx"]:
                    data["sfxUrl"] = line["sfxUrl"] = pend["sfx"]
                if pend["trans"]:
                    data["transition"], data["transitionMs"] = "fade", pend["trans"]
                if pend["set"]:
                    # 變數另開一張不帶文字的 setVariable 卡；帶文字的話 Larch 不套自訂對話框（字壓在圖上、工具列消失）
                    sid = cid + "s"
                    add(sid, {"type": "setVariable", "title": f"{sc['id']} {sc['title']}", "variableOps": pend["set"],
                              "background": cur_cg, "stage": {"actors": []}, "characterLayers": []})
                    first.setdefault(sc["id"], sid); tails = [(sid, None)]
                pend = {"bgm": None, "sfx": None, "set": [], "trans": None}
                add(cid, data); first.setdefault(sc["id"], cid)
                # 條件邊在預設邊之前（播放器先判有條件的，第一條無條件的當預設）
                tails = [(cid, None)]
        # 場尾沒有 goto：接到下一場（由下一張 add 的卡接上）
    # 條件邊與跳轉
    cond_edges = [(src, f"{t}", {"kind": "variable", "variable": v, "op": "gte", "value": n}) for src, v, n, t in pending_if]
    final = []
    for src, h, t in gotos:
        if t == "@end": continue
        final.append((src, h, t, None))
    for src, t, c in cond_edges:
        final.append((src, None, t, c))
    for src, h, t, c in final:
        if t not in first: raise SystemExit(f"跳轉目標沒有卡：{t}")
        edge(src, first[t], h, c)
    # 條件邊排到同一來源的無條件邊前面
    order = {id(e): (e["source"], 0 if e.get("data") else 1, i) for i, e in enumerate(edges)}
    edges.sort(key=lambda e: order[id(e)])
    for i, e in enumerate(edges):
        e["id"] = f"e{i:03d}-{e['source']}-{e['target']}"
    st = os.environ.get("TEST_START")  # 只給雲端測試用：從指定的卡開始播（測完要不帶它重新 build、push）
    if st:
        k = next(i for i, n in enumerate(nodes) if n["id"] == st); nodes.insert(0, nodes.pop(k))
    nodes[0]["data"]["start"] = True
    nodes[-1]["data"]["chapterEnd"] = True
    for i, nd in enumerate(nodes):
        nd["position"] = {"x": (i % 10) * 320, "y": (i // 10) * 220}

    characters = [{"id": "character-me", "name": "我", "role": "旁白"}]
    characters += [{"id": f"character-{CHAR_IDS[k]}", "name": v, "role": v} for k, v in NAMES.items()]
    variables = [{"id": v, "name": v, "type": "number", "defaultValue": 0} for v in VARS]
    board = {"id": "board-main", "kind": "story", "mode": "story", "name": TITLE, "nodes": nodes, "edges": edges}
    cover = A.get("cg/title", "")
    settings = {"titleScreenEnabled": True, "titleCoverImage": cover, "projectThumbnail": cover,
                "titleScreen": {"bgm": A.get("bgm/bgm_title", ""), "layers": [
                    {"id": "name", "kind": "text", "role": "title", "text": TITLE, "x": 50, "y": 20, "size": 7, "width": 80},
                    {"id": "action-start", "kind": "button", "action": "start", "text": "開始", "icon": True, "x": 50, "y": 80, "size": 1.25, "width": 19},
                    {"id": "action-continue", "kind": "button", "action": "continue", "text": "繼續", "icon": True, "x": 50, "y": 89, "size": 1.25, "width": 19}]},
                "stageFit": "auto", "keepActorsInFrame": False, "phoneOrientation": "landscape",
                "resolution": {"width": 1920, "height": 1080}, "cgGalleryEnabled": False, "returnToTitleOnEnd": True}
    # 介面（亞澤 12-06 看過 review/ui/ 三張草圖說方向對）：vn/ui/ 的標題、對話框 HTML 與選項、選單 CSS。
    # 對話框透明滿版、字型用內建芫荽；平台工具列整排關掉，改用對話框裡自己的蠟筆圖示按鈕。
    settings["dialogueUi"] = {"preset": "custom", "fontFamily": "iansui", "fontSize": 22, "textColor": "#3b2a1e", "speakerColor": "#3b2a1e",
                              "accentColor": "#e07a1f", "panelColor": "#fbf7ef", "panelOpacity": 0, "panelWidth": 100, "panelPadding": 0,
                              "panelOffset": 0, "borderColor": "#fbf7ef", "borderRadius": 0, "backdropBlur": 0, "presentation": "plain", "textOverflow": "grow"}
    settings["playerQuickActions"] = {k: False for k in ("save", "load", "back", "history", "auto", "skip", "hide", "fullscreen", "screenshot", "title", "settings")}
    settings["showEmotionLabel"] = False
    settings["customInterfaces"] = {k: {"enabled": True, "html": ui_part(f, A)} for k, f in
                                    (("title", "title.html"), ("dialogue", "dialogue.html"), ("choices", "choices.css"), ("menu", "menu.css"))}
    return {"id": "project-box-cat-local", "name": TITLE, "description": DESC, "schemaVersion": 1,
            "locale": "zh-Hant", "languages": [{"code": "zh-Hant", "label": "繁體中文", "voiceMode": "shared"}],
            "activeBoardId": "board-main", "startBoardId": "board-main", "boardOrder": ["board-main"],
            "variables": variables, "characters": characters, "media": [], "settings": settings, "boards": [board]}


def ui_part(name, A):
    if A_CSS is not None:  # CSS 部位用到的圖，在每個部位都用同一個媒體庫網址：標題畫面先載過，第一個選項出現時已在快取，不會先閃出沒底圖的字
        css_keys = {"ui/" + k for f in ("choices.css", "menu.css") for k in re.findall(r"\{\{ui:([a-z0-9_]+)\}\}", (V / "ui" / f).read_text(encoding="utf-8"))}
        A = {k: (A_CSS[k] if name.endswith(".css") or k in css_keys else v) for k, v in A.items()}
    """vn/ui/ 的介面檔，{{ui:名字}} 換成 assets.json 的 ui/名字：本機路徑加 /files/（larch-preview 從 vn/ 供檔），雲端是媒體庫網址。"""
    def url(m):
        v = A.get("ui/" + m.group(1))
        if not v: raise SystemExit(f"vn/ui/{name} 用到 ui/{m.group(1)}，assets.json 沒有")
        return "/files/" + v if v.startswith("local/") else v
    return re.sub(r"\{\{ui:([a-z0-9_]+)\}\}", url, (V / "ui" / name).read_text(encoding="utf-8"))


def needed(scenes):
    keys = set()
    for sc in scenes:
        for it in sc["items"]:
            if it[0] in ("cg", "bgm", "sfx"): keys.add(f"{it[0]}/{it[1]}")
    return sorted(keys)


def main():
    global SITE, A_CSS
    remote = "--remote" in sys.argv
    SITE = SITE_REMOTE if remote else SITE_LOCAL
    scenes = parse(ROOT / "script/script.md")
    ap = V / "assets.json"
    A = json.loads(ap.read_text()) if ap.exists() else {}
    for k in needed(scenes):
        A.setdefault(k, "")
    ap.write_text(json.dumps(dict(sorted(A.items())), ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    if remote:
        M = json.loads((V / "media.json").read_text())
        missing = [k for k, v in A.items() if v.startswith("local/") and v not in M]
        if missing: raise SystemExit(f"還沒上傳：{missing[:5]}")
        A = {k: (M.get(v, v)) for k, v in A.items()}
    if "--cdn" in sys.argv:  # 素材改走 jsDelivr（vn/cdn.json 由 tools/cdn.py 產生，--publish 過才可推，見 docs/cdn.md）
        C = json.loads((V / "cdn.json").read_text())
        if C.get("dryRun"): print("注意：vn/cdn.json 還是乾跑結果，tag 尚未推上去，這份 JSON 只能檢查、不能推")
        REPO_DIR = {"local/cg/": "art/web/", "local/audio/": "audio/out/", "local/ui/": "art/ui/web/"}
        def cdn(local):
            for a, b in REPO_DIR.items():
                if local.startswith(a): return C["assets"].get(b + local[len(a):])
        A_CSS = dict(A)  # 換 jsDelivr 前的媒體庫網址，給 CSS 部位用
        A0 = json.loads(ap.read_text())
        A = {k: (cdn(A0[k]) or v) for k, v in A.items()}
    P = compile_project(scenes, A)
    out = V / ("project_remote.json" if remote else "project.json")
    out.write_text(json.dumps(P, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    b = P["boards"][0]
    print(f"{out.name}：卡 {len(b['nodes'])}　線 {len(b['edges'])}　缺素材 {sum(1 for v in A.values() if not v)}")


if __name__ == "__main__":
    main()
