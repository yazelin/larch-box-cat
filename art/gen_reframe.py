#!/usr/bin/env python3
"""重新構圖：內容照現行定稿（art/ref/<id>_v1.png 當最後一張參考圖），只把箱子上寫字那一面移到對話框與選項鈕擋不到的地方。
python3 art/gen_reframe.py <id>… [-n 2]  → art/cand/<id>_r<k>.png（只走 .11）
播放時（1280×720，原圖 1536×1024 上下各裁 80px）：對話框從原圖 y≈632 往下；選項鈕在原圖 x 528–1038、y 402–518。"""
import json, os, subprocess, sys, concurrent.futures as cf
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GEN = os.path.expanduser("~/octaink/art/gen11.py")
S = json.load(open(os.path.join(R, "art/shots.json"), encoding="utf-8"))
SIDE = {"e_night": "RIGHT", "f_mybox": "RIGHT"}   # 有選項鈕的頁：寫字那一面要在左或右三分之一
BAND = ("FRAMING (most important): the camera is at floor level, as low as a cat's eyes, close to the cardboard box, so the box is drawn big. "
        "The whole side of the box with the red scribbles and the red heart is completely visible and lies inside the band between 20 and 55 percent of the picture height, measured from the top. "
        "Below 60 percent of the picture height there is only floor, rug, blanket or legs, nothing important.")
def prompt(s):
    p = S["prefix"] + " " + s["prompt"].split(" Composition:")[0] + " " + BAND
    if s["id"] in SIDE: p += f" That side of the box is in the {SIDE[s['id']]} third of the picture; the centre of the picture at middle height is plain background."
    return p + " Keep the same scene, the same people, objects, colours and mood as the LAST reference image; only change the camera framing as described."
# --draft：把定稿縮小貼到上方當構圖草稿（只當參考圖，產出是整張重畫）。DRAFT[id] = (縮放, 水平對齊)
DRAFT = {"d_name": (0.74, "c"), "d_sleep": (0.74, "c"), "f_climb": (0.74, "c"), "f_mybox": (0.70, "r"), "e_night": (0.74, "r"),
         "e_thunder": (0.78, "c"), "f_feet": (0.78, "c"), "f_lift": (0.78, "c")}
from PIL import Image, ImageFilter
def draft(i):
    src = Image.open(os.path.join(R, "art/ref", i + "_v1.png")).convert("RGB").resize((1536, 1024))
    k, al = DRAFT[i]
    bg = src.filter(ImageFilter.GaussianBlur(40))
    sm = src.resize((int(1536 * k), int(1024 * k)))
    x = {"c": (1536 - sm.width) // 2, "r": 1536 - sm.width, "l": 0}[al]
    bg.paste(sm, (x, 60)); out = os.path.join(R, "art/cand", i + "_draft.png"); bg.save(out); return out
DRAFT_TXT = (" The LAST reference image is a rough layout draft: copy its layout exactly, every object at the same position and the same size as in the draft. "
             "Redraw it cleanly as one continuous crayon drawing; continue the floor, walls and furniture naturally into the blurry border areas so nothing looks cut, framed or pasted. "
             "The lower part of the picture is plain floor, rug or blanket.")
use_draft = "--draft" in sys.argv
# --layout：不給定稿參考圖（定稿會把構圖拉回原樣），用場景裡的實際擺放把寫字的那一面抬到畫面中段
EDGE = (" The whole front side of the box with the red scribbles and the red heart is completely visible, facing the viewer, and lies between 30 and 56 percent of the picture height measured from the top. "
        "The bottom 40 percent of the picture is open empty floor (or rug / blanket), with nothing important in it.")
LAYOUT = {
 "d_name": "Layout: the box stands on a low wooden coffee table in the middle of the picture, so it is raised up; the new owner kneels on the floor in front of the table and reaches up to draw on the box; we see her yellow sleeves and hands at the box, and her blue-jeans knees small at the bottom.",
 "d_sleep": "Layout: seen from across the room at a cat's eye height: the box stands on the floor right beside the bed, against the far wall, far away in the background, small: the box is about one quarter of the picture width; the floor line where the wall meets the floor is at about 48 percent of the picture height, and the box's bottom edge sits on that line.",
 "e_night": "Layout: seen from across the room at a cat's eye height: the box stands on the floor beside the bed against the far wall, far away in the background, in the RIGHT third of the picture (its left edge at about 70 percent of the picture width), small: about one fifth of the picture width; the floor line where the wall meets the floor is at about 48 percent of the picture height, and the box's bottom edge sits on that line; the centre of the picture at middle height is plain dark wall.",
 "e_thunder": "Layout: she sits cross-legged on the bed and hugs the box up high against her chest, so the box is in the upper middle of the picture; her crossed legs and the blanket fill the bottom of the picture.",
 "f_feet": "Layout: from under the bed at a cat's eye height: her box stands a few steps away against the far wall beside the bed, in the middle distance, medium size; the floor line where the wall meets the floor is at about 56 percent of the picture height; the movers' legs walk past behind it.",
 "f_climb": "Layout: seen at a cat's eye height from across the room: her box stands on the floor against the far wall beside the bed, in the middle distance, medium size; the floor line where the wall meets the floor is at about 56 percent of the picture height; the cat is climbing into it.",
 "f_lift": "Layout: the open sky-blue carrier stands on a low wooden bench against the wall, raised up in the middle of the picture; the person kneels on the floor in front of the bench, close to us: her two arms in yellow sleeves come up from the BOTTOM edge of the picture and hold the box from below and from the sides, setting it into the carrier; her blue-jeans knees are at the bottom corners. No arms come from the top of the picture.",
 "f_mybox": "Layout: seen from across the room at a cat's eye height, night: on the far LEFT edge is the open bedroom door showing the dark living room full of moving boxes, and next to it the bed; the middle of the picture is plain moonlit wall with the window high up. Her box stands on the floor against the far wall near the RIGHT edge of the picture (its left edge at about 70 percent of the picture width), far away in the background, small: about one fifth of the picture width; the floor line where the wall meets the floor is at about 48 percent of the picture height, and the box's bottom edge sits on that line. The cat stands right beside the box on its right side, poking her head into it.",
}
use_layout = "--layout" in sys.argv
args = [a for a in sys.argv[1:] if not a.startswith("-") and not a.isdigit()]
n = int(sys.argv[sys.argv.index("-n") + 1]) if "-n" in sys.argv else 2
jobs = [(s, k) for s in S["shots"] if s["id"] in args for k in range(1, n + 1)]
def run(job):
    s, k = job
    out = os.path.join(R, "art/cand", f"{s['id']}_{('m' if '--v2' in sys.argv else 'l') if use_layout else 'd' if use_draft else 'r'}{k}.png")
    last = draft(s["id"]) if use_draft else os.path.join(R, "art/ref", s["id"] + "_v1.png")
    refs = [os.path.join(R, r) for r in s.get("refs", [])] + ([] if use_layout else [last])
    pr = (S["prefix"] + " " + s["prompt"].split(" Composition:")[0] + " " + LAYOUT[s["id"]] + EDGE) if use_layout else (S["prefix"] + " " + s["prompt"].split(" Composition:")[0] + DRAFT_TXT) if use_draft else prompt(s)
    r = subprocess.run(["python3", GEN, pr, out, *refs, "--size", "1536x1024"], cwd=os.path.expanduser("~/octaink"), capture_output=True, text=True)
    return f"{s['id']}_r{k}", "ok" if r.returncode == 0 else "FAIL " + r.stderr[-300:]
with cf.ThreadPoolExecutor(3) as ex:
    for a, b in ex.map(run, jobs): print(a, b, flush=True)
