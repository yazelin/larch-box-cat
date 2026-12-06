# -*- coding: utf-8 -*-
"""《第一個上車的是我》的配樂：走 .11 gemini-web /api/music（做法照 ~/larch-mimic-reborn/tools/music.py），產完切循環、-16 LUFS。
網址從 ~/larch-eleven-minutes/art/music.py 讀、金鑰從 ~/.bashrc 的 GEMINI_IMAGE_KEY 讀，都不進 repo。
  python3 tools/music.py gen [名字…]   → music/raw/<名字>.mp3（不進 repo）
  python3 tools/music.py loop [名字…]  → music/out/bgm-<名字>.mp3"""
import base64, importlib.util, json, os, re, ssl, subprocess, sys, threading, urllib.request
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW, OUT = os.path.join(R, "audio/raw"), os.path.join(R, "audio/out")
URL = re.search(r"^URL = '([^']+)'", open(os.path.expanduser("~/larch-eleven-minutes/art/music.py")).read(), re.M).group(1)
CTX = ssl._create_unverified_context()
CAT = "solo felt piano with a music box and soft acoustic guitar, simple childlike melody, like a crayon drawing, gentle and intimate"
TRACKS = {
 "bgm_home": f"An ordinary afternoon at home with a cat, boxes everywhere for moving day: {CAT}, warm and playful, light, 88 BPM, major key, instrumental, no vocals, loopable",
 "bgm_empty": f"An empty apartment after everyone moved out, a cat waiting alone by the door for days: solo felt piano only, a simple childlike melody played very slowly with long silences between phrases, soft room reverb, no guitar, no drums, no strings, lonely but tender, 56 BPM, minor key, instrumental, no vocals, loopable",
 "bgm_shelter": f"A frightened cat hiding in a cardboard box at an animal shelter, a gentle hand waiting every morning: {CAT}, one soft cello line under the piano, small and quiet the whole time, steady low volume, no drums, no percussion, no orchestra swell, no climax, 66 BPM, minor key with a few hopeful notes, instrumental, no vocals, loopable",
 "bgm_new": f"Being carried home in a cardboard box, a new home and a new name: {CAT}, soft strings swell under the piano, deeply warm and tearful happiness, 72 BPM, major key, instrumental, no vocals, loopable",
}
def key():
    for line in open(os.path.expanduser("~/.bashrc"), encoding="utf-8"):
        if line.startswith("export GEMINI_IMAGE_KEY="): return line.split("=", 1)[1].strip().strip('"')
    raise SystemExit("找不到 GEMINI_IMAGE_KEY")
def one(name, k, tries=4):
    os.makedirs(RAW, exist_ok=True)
    if os.path.exists(os.path.join(RAW, f"{name}.mp3")): return
    for n in range(tries):
        req = urllib.request.Request(URL, method="POST", data=json.dumps({"prompt": TRACKS[name], "timeout": 720}).encode(),
                                     headers={"Content-Type": "application/json", "x-goog-api-key": k})
        try: d = json.load(urllib.request.urlopen(req, timeout=900, context=CTX))
        except Exception as e: print(f"{name} 第{n+1}次 例外 {e!r}", flush=True); continue
        if d.get("success"):
            open(os.path.join(RAW, f"{name}.mp3"), "wb").write(base64.b64decode(d["audio"])); print(f"{name} 好了", flush=True); return
        print(f"{name} 第{n+1}次 失敗 {d.get('message') or d.get('error')}", flush=True)
def loop(name):
    spec = importlib.util.spec_from_file_location("tybgm", os.path.expanduser("~/larch-taoyuan/bgm.py"))
    B = importlib.util.module_from_spec(spec); spec.loader.exec_module(B)
    src = os.path.join(RAW, f"{name}.mp3"); os.makedirs(OUT, exist_ok=True); out = os.path.join(OUT, f"bgm-{name}.mp3")
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", src], capture_output=True, text=True).stdout)
    B.LEN = min(90, int(dur) - 4); base, best = B.find_start(src), None
    for off in [0, .5, -.5, 1, -1, 1.5, -1.5, 2, -2]:
        s = max(0.0, base + off); B.make(src, s, out); z, d = B.seam_score(out)
        if best is None or abs(z) < abs(best[0]): best = (z, s, d)
        if abs(z) < 3: break
    z, s, d = best; B.make(src, s, out); print(f"{name} {dur:.0f} 秒 → 循環 {d:.1f} 秒 z={z:+.1f}", flush=True)
if __name__ == "__main__":
    cmd, names = sys.argv[1], sys.argv[2:] or list(TRACKS)
    if cmd == "gen":
        k = key(); sem = threading.Semaphore(2)
        def run(n):
            with sem: one(n, k)
        ts = [threading.Thread(target=run, args=(n,)) for n in names]
        for t in ts: t.start()
        for t in ts: t.join()
    elif cmd == "loop":
        for n in names: loop(n)
