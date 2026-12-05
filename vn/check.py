#!/usr/bin/env python3
"""檢查專案 JSON：python3 vn/check.py vn/project.json [--assets]
(a) 帶變數的模擬：窮舉所有選項組合，每一條都要走到片尾最後一卡
(b) 互動二（trust 選擇）任何選法 ≤4 次就離開
(c) 互動一（box1–3）三次後一定前進：選項卡只有一個出口
(d) 變數都有預設值；(e) 邊的兩端存在、無孤島、無空白對話卡、非對話卡不帶文字；(f) 有字的 CG 先有一張只看圖的頁；--assets 時每張卡都要有背景"""
import json, sys

P = json.load(open(sys.argv[1], encoding="utf-8"))
B = P["boards"][0]
N = {n["id"]: n for n in B["nodes"]}
out = {}
for e in B["edges"]:
    out.setdefault(e["source"], []).append(e)
errs = []
for e in B["edges"]:
    if e["source"] not in N or e["target"] not in N:
        errs.append(f"邊兩端不存在：{e['id']}")
has_in = {e["target"] for e in B["edges"]}
start = next(n["id"] for n in B["nodes"] if n["data"].get("start"))
end = next(n["id"] for n in B["nodes"] if n["data"].get("chapterEnd"))
for n in B["nodes"]:
    if n["id"] != start and n["id"] not in has_in:
        errs.append(f"孤島：{n['id']}")
    if n["data"]["type"] in ("dialogue", "choice") and not str(n["data"].get("text", "")).strip():
        errs.append(f"空白卡：{n['id']}")
    # 非對話卡帶文字，Larch 不套自訂對話框（字壓在圖上、工具列消失）
    if n["data"]["type"] not in ("dialogue", "choice") and (str(n["data"].get("text", "")).strip() or n["data"].get("dialogueLines")):
        errs.append(f"非對話卡帶文字：{n['id']}")
    if "--assets" in sys.argv and not n["data"].get("background"):
        errs.append(f"沒有背景：{n['id']}")
# 有字的 CG：字要整張看得到。第一次出現時一定先接一張只看圖的場景卡（不帶對話框），
# 紙的位置（16:9 上下各裁 8%、對話框蓋住下方約 38%）另外用實際播放截圖驗：vn/test/card_shots.mjs，清單見 docs/驗收清單.md。
TEXT_CG = ("note_closeup", "e_reply")
seen = set()
for n in B["nodes"]:
    bg = n["data"].get("background", "")
    for t in TEXT_CG:
        if f"/{t}." in bg and t not in seen:
            seen.add(t)
            if n["data"]["type"] != "scene" or n["data"].get("narrationGradient") is not False:
                errs.append(f"有字的 CG {t} 第一次出現在 {n['id']}，前面沒有只看圖的頁")
if "--assets" in sys.argv and seen != set(TEXT_CG):
    errs.append(f"有字的 CG 沒用到：{set(TEXT_CG) - seen}")
defaults = {v["id"]: v.get("defaultValue") for v in P["variables"]}
if any(v is None for v in defaults.values()):
    errs.append(f"變數沒有預設值：{defaults}")


def test(c, env):
    return c["op"] == "gte" and env.get(c["variable"], 0) >= c["value"]


def walk(choices):
    """choices：每遇到一張多選卡就從這個序列取一個索引；回傳 (走到片尾?, 走過的卡, 用掉幾個選擇, trust 選擇次數)"""
    env, cur, path, used, trust_n = dict(defaults), start, [], 0, 0
    for _ in range(2000):
        nd = N[cur]["data"]; path.append(cur)
        for op in nd.get("variableOps", []):
            env[op["variable"]] = env.get(op["variable"], 0) + op["value"]
        if cur == end:
            return True, path, used, trust_n
        es = out.get(cur, [])
        if nd["type"] == "choice":
            k = choices[used] if used < len(choices) and len(nd["choices"]) > 1 else 0
            if len(nd["choices"]) > 1:
                used += 1
                if "C2c" in cur: trust_n += 1
            nxt = [e for e in es if e.get("sourceHandle") == f"choice-{k}"]
        else:
            nxt = [e for e in es if e.get("data") and test(e["data"]["condition"], env)] or [e for e in es if not e.get("data")]
        if not nxt:
            return False, path, used, trust_n
        cur = nxt[0]["target"]
    return False, path, used, trust_n


import itertools
worst = 0
for combo in itertools.product((0, 1), repeat=6):
    ok, path, used, tn = walk(list(combo))
    if not ok:
        errs.append(f"選法 {combo[:used+1]} 走不到片尾，停在 {path[-1]}"); break
    worst = max(worst, tn)
if worst > 4:
    errs.append(f"互動二最多要選 {worst} 次")
for n in B["nodes"]:
    d = n["data"]
    if d["type"] == "choice" and len(d["choices"]) == 1 and len(out.get(n["id"], [])) != 1:
        errs.append(f"單選卡出口不是一條：{n['id']}")
for e in errs:
    print(e)
ok, p_sniff, _, _ = walk([1] * 6)
ok2, p_shy, _, _ = walk([0] * 6)
print(f"卡 {len(N)}　全聞 {len(p_sniff)} 張　全縮 {len(p_shy)} 張　互動二最多 {worst} 次　錯誤 {len(errs)}")
sys.exit(1 if errs else 0)
