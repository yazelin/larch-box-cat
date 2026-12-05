#!/usr/bin/env python3
"""《紙箱》劇本檢查。用法：python3 tools/lint_script.py script/script.md
退出碼 0＝全過。檢查：人的台詞總數、每行字數、半形標點、貓旁白禁用詞、互動一與三按鈕文字、跳轉目標存在。"""
import re, sys

SPEAKERS = ("小芽", "媽媽", "爸爸", "阿嬤", "志工", "來看貓的人", "新主人")
MAX_HUMAN = 26  # 12-06 第二版：加小芽與來看貓的人（設計文件第九節）
MAX_LEN = 60
BANNED_IN_CAT = ("收容所", "領養", "認養", "租約", "房東", "動保")
HALF = re.compile(r"[,.!?:;]")
SCENE = re.compile(r"^## ([A-Z][0-9A-Za-z]*)\s+(.+)$")
TAG = re.compile(r"^\[(\w+):(.*)\]$")
OPT = re.compile(r"^- (.+?) -> (\S+)$")
SAY = re.compile(r"^(" + "|".join(SPEAKERS) + r")：(.+)$")


def lint(path):
    errs, scenes, targets, human = [], set(), [], 0
    choices = {}
    cur, in_end = None, False
    for n, raw in enumerate(open(path, encoding="utf-8"), 1):
        s = raw.rstrip("\n").strip()
        if not s or s.startswith("<!--") or s.startswith("# "):
            continue
        m = SCENE.match(s)
        if m:
            cur = m.group(1); scenes.add(cur); in_end = cur.startswith("END"); continue
        m = TAG.match(s)
        if m:
            k, v = m.group(1), m.group(2)
            if k == "choice":
                choices[v.strip()] = []; last_choice = v.strip()
            for t in re.findall(r"->\s*(\S+)", v):
                targets.append((n, t))
            if k == "goto":
                targets.append((n, v.strip()))
            continue
        m = OPT.match(s)
        if m:
            choices[last_choice].append(m.group(1)); targets.append((n, m.group(2)))
            if HALF.search(m.group(1)): errs.append(f"{n}: 半形標點：{s}")
            continue
        text = s
        m = SAY.match(s)
        if m:
            human += 1; text = m.group(2)
        elif "：" in s.split("」")[0][:6] and not s.startswith("「"):
            errs.append(f"{n}: 不明說話者：{s}")
        if len(text) > MAX_LEN:
            errs.append(f"{n}: 超過 {MAX_LEN} 字（{len(text)}）：{text}")
        if HALF.search(text) and not in_end:
            errs.append(f"{n}: 半形標點：{text}")
        if not m and not in_end:
            for w in BANNED_IN_CAT:
                if w in text:
                    errs.append(f"{n}: 貓旁白出現「{w}」：{text}")
    if human > MAX_HUMAN:
        errs.append(f"人的台詞 {human} 句，超過 {MAX_HUMAN}")
    for n, t in targets:
        if t != "@end" and t not in scenes:
            errs.append(f"{n}: 跳轉目標不存在：{t}")
    box = [v for k, v in choices.items() if k.startswith("box")]
    if len(box) < 2 or any(v != box[0] for v in box):
        errs.append(f"「爬進紙箱」互動按鈕文字不一致或不足兩處：{box}")
    return errs, human, len(scenes)


if __name__ == "__main__":
    errs, human, ns = lint(sys.argv[1])
    for e in errs:
        print(e)
    print(f"場 {ns}　人的台詞 {human}　錯誤 {len(errs)}")
    sys.exit(1 if errs else 0)
