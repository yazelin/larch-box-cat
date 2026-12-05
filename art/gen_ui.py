#!/usr/bin/env python3
"""介面零件：蠟筆畫在圖畫紙上、膠帶黏的樣子，畫在純洋紅底上方便去背。只走 .11。用法：python3 art/gen_ui.py [id…]"""
import os, subprocess, sys, concurrent.futures as cf
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GEN = os.path.expanduser("~/octaink/art/gen11.py"); REF = os.path.join(R, "art/test/t1b_old_home_childlike.png")
BASE = ("Drawn like a genuine child's wax crayon drawing on white drawing paper, scribbly strokes with white paper gaps, wobbly lines. "
        "The objects lie on a perfectly flat solid pure magenta background (#FF00FF) that fills everything around them, no shadow on the magenta, no texture on the magenta. "
        "No text, no letters, no numbers. Do not use any pink or purple crayon. ")
PARTS = {
 "ui_panel": "One long horizontal strip of white drawing paper, about seven times wider than tall, filling most of the width, slightly tilted, with gently torn uneven edges; two short pieces of beige masking tape stuck across its top-left and top-right corners; just inside the edge, a wobbly double border drawn with orange and brown crayon; the inside of the strip is blank white paper.",
 "ui_buttons": "Three separate small rectangular cards of white drawing paper stacked vertically with magenta gaps between them, each about five times wider than tall, each slightly tilted a different way, each with a wobbly brown crayon border and a small orange crayon cat paw print near its left end, the rest of each card blank white. One small piece of beige masking tape on the left end of each card.",
 "ui_name": "Two separate small tags cut from yellow construction paper, side by side with magenta gap, each about three times wider than tall, colored with yellow crayon, a wobbly orange crayon border, one small piece of beige masking tape on the top edge of each tag, blank inside.",
 "ui_icons": "Two rows of four separate small square cards of white drawing paper, eight cards in total, with wide magenta gaps between all of them, each card slightly tilted, each with a wobbly brown crayon border; on each card one big simple crayon doodle filling most of the card, drawn in brown, orange, yellow and black crayon so a five-year-old can tell what it is. Top row from left to right: a closed cardboard box with a tape line on top; an open cardboard box with its flaps up; a small notebook with a spiral; one orange cat paw print. Bottom row from left to right: two orange cat paw prints side by side; an orange cat face with both eyes closed as two curved lines; a small house with a triangle roof and a door; one yellow crayon stick lying diagonally.",
 "ui_tabs": "A row of eight separate tiny square cards of white drawing paper with magenta gaps between them, each with a wobbly brown crayon border; on each card one simple crayon doodle icon in brown and orange: a floppy disk, an open folder, a clock, a play triangle, a double arrow, a closed eye, a house, a gear.",
}
def run(k):
    out = os.path.join(R, "art/ui", k + ".png")
    if os.path.exists(out) and k not in sys.argv[1:]: return k, "skip"
    r = subprocess.run(["python3", GEN, BASE + PARTS[k] + " The picture contains only these paper pieces on the magenta background; no room, no cat, no people, no scenery.", out, "--size", "1536x1024"], cwd=os.path.expanduser("~/octaink"), capture_output=True, text=True)
    return k, "ok" if r.returncode == 0 else "FAIL " + r.stderr[-300:]
with cf.ThreadPoolExecutor(2) as ex:
    for k, st in ex.map(run, list(PARTS)): print(k, st, flush=True)
