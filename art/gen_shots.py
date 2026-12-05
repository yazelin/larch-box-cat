#!/usr/bin/env python3
"""依 art/shots.json 產 CG：python3 art/gen_shots.py [id…] [--force] [-j 3]
只走 .11（~/octaink/art/gen11.py）；原檔 art/cg/<id>.png 已存在就跳過（--force 重產會先把舊檔改名 .old.png 保留）。"""
import json, os, subprocess, sys, concurrent.futures as cf
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GEN = os.path.expanduser("~/octaink/art/gen11.py")
shots = json.load(open(os.path.join(R, "art/shots.json"), encoding="utf-8"))
P = shots["prefix"]
args = [a for a in sys.argv[1:] if not a.startswith("-")]
force = "--force" in sys.argv
j = int(sys.argv[sys.argv.index("-j") + 1]) if "-j" in sys.argv else 3
if "-j" in sys.argv: args.remove(str(j))
todo = [s for s in shots["shots"] if (not args or s["id"] in args)]

def run(s):
    out = os.path.join(R, "art/cg", s["id"] + ".png")
    if os.path.exists(out):
        if not force: return s["id"], "skip"
        os.replace(out, out[:-4] + ".old.png")
    refs = [os.path.join(R, r) for r in s.get("refs", [])]
    r = subprocess.run(["python3", GEN, P + " " + s["prompt"], out, *refs, "--size", "1536x1024"],
                       cwd=os.path.expanduser("~/octaink"), capture_output=True, text=True)
    return s["id"], ("ok" if r.returncode == 0 else "FAIL " + r.stderr[-300:])

with cf.ThreadPoolExecutor(j) as ex:
    for sid, st in ex.map(run, todo):
        print(sid, st, flush=True)
        if st.startswith("FAIL"): sys.exit(2)
