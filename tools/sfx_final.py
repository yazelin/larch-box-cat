#!/usr/bin/env python3
"""遊戲裡實際用的音效與配樂：從原始錄音（audio/sfx_raw、audio/raw）重做到 audio/out/，對齊響度、嵌封面。
  python3 tools/sfx_final.py            全部重做並印響度表（改前改後）
  python3 tools/sfx_final.py purr cry   只做這幾個

響度標準（2026-12-06 亞澤：配樂比音效大很多，要統一；只調音檔，不設 Larch 的任何音量欄位）
Larch 預設播放音量：卡片配樂 0.35（-9.1 dB）、音效 0.8（-1.9 dB）、標題配樂 0.7（-3.1 dB）。
目標是「遊戲裡聽到的」：配樂約 -25 LUFS，一般音效出現那一段約 -18（高 7 LU）。換回音檔：
  配樂整合響度 -16 LUFS（tools/music.py 已是 -16；標題另做 bgm_title -22，開場才不會比遊戲裡大 6 dB）
  音效：一般 -16（腳步 -18、敲門與心跳 -17：瞬間音峰值尖，硬推到 -16 要壓很多，敲擊的頭會扁掉）、呼嚕 -14／-15（低頻聽起來小，再高 1～2 LU）、近雷 -15、遠雷 -19（比近雷小、仍比配樂大）、收容所環境 -18
  「出現那一段」：3 秒以上量短期響度（3 秒窗）最大值，短於 3 秒量整段整合響度。
後製：純增益到目標，峰值超過 -1.5 dBTP 才用限制器收（不削波）；不移調；頭尾淡入淡出都在 tools/sfx_make.py 的剪輯裡。
封面：每個檔嵌該聲音出場那張 CG 裁正方形＋標題、作者、出處（公開站播放器顯示得到）。"""
import json, os, re, subprocess, sys, importlib.util, shutil
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(R, "tools"))
_argv, sys.argv = sys.argv, [sys.argv[0]]
import sfx_make as M  # noqa: E402
sys.argv = _argv
OUT, CAND, TMP = os.path.join(R, "audio/out"), M.OUT, os.path.join(R, "audio/sfx_cand/_final")
os.makedirs(TMP, exist_ok=True)
SRC = json.load(open(os.path.join(R, "audio/sfx_raw/sources.json"), encoding="utf-8"))

def ff(a): subprocess.run(["ffmpeg", "-v", "error", "-y", *a], check=True)

def loud(p):
    """回傳 (整合 LUFS, 短期最大 LUFS, 真峰值 dBTP, 長度秒)。"""
    r = subprocess.run(["ffmpeg", "-v", "verbose", "-nostats", "-i", p, "-af", "ebur128=peak=true:framelog=verbose", "-f", "null", "-"],
                       capture_output=True, text=True).stderr
    S = [float(x) for x in re.findall(r" S:\s*(-?[\d.]+)", r) if float(x) > -120]
    I = float(re.findall(r"I:\s*(-?[\d.]+) LUFS", r)[-1]); tp = float(re.findall(r"Peak:\s*(-?[\d.]+) dBFS", r)[-1])
    d = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p], capture_output=True, text=True).stdout)
    return I, (max(S) if S else I), tp, d

def seg(p):
    I, S, tp, d = loud(p); return S if d >= 3 else I

# 名稱 → (做法, 目標, 封面 CG, 用途, 來源 Freesound id 們)
def cand(use, v):   return lambda tmp: (M.simple(f"_{use}", *M.CANDS[use][v]), shutil.move(os.path.join(CAND, f"_{use}.mp3"), tmp))
def thun(use, v):   return lambda tmp: (M.thunder(f"_{use}", *M.THUNDER[use][v]), shutil.move(os.path.join(CAND, f"_{use}.mp3"), tmp))
def cry(tmp):       M.cry("_cry", "506723", [(0.1, 1.3), (1.7, 0.9), (3.0, 0.9), (4.4, 0.9), (6.3, 0.9)]); shutil.move(os.path.join(CAND, "_cry.mp3"), tmp)
def shelter(tmp):   M.shelter("_shelter", "479628", 0.5, -10); shutil.move(os.path.join(CAND, "_shelter.mp3"), tmp)
def plain(i, ss, t, fi, fo, hp=80):
    return lambda tmp: ff(["-ss", str(ss), "-t", str(t), "-i", M.src(i), "-ac", "1", "-ar", "44100",
                           "-af", f"highpass=f={hp},afade=t=in:d={fi}:curve=tri,afade=t=out:st={t - fo:.2f}:d={fo}", "-b:a", "192k", tmp])
def long_thunder(b_at, a_first=True):
    """雷一陣一陣：574412（thunder_new_a 那聲）與 505113（thunder_new_b，剪到 5 秒、尾巴淡掉，鳥叫在後面不進來）錯開疊，結尾 2 秒淡出。"""
    def f(tmp):
        A = f"[0]aformat=channel_layouts=mono,highpass=f=30,afade=t=in:d=0.05,afade=t=out:st=5:d=2"
        B = f"[1]aformat=channel_layouts=mono,highpass=f=30,afade=t=in:d=0.05,afade=t=out:st=3.5:d=1.5"
        da, db = (0, b_at) if a_first else (b_at, 0)
        total = b_at + 7.2
        ff(["-ss", "2.10", "-t", "7", "-i", M.src("574412"), "-ss", "0.55", "-t", "5", "-i", M.src("505113"), "-filter_complex",
            f"{A},adelay={int(da * 1000)}[a];{B},volume=-2dB,adelay={int(db * 1000)}[b];[a][b]amix=inputs=2:normalize=0:duration=longest,"
            f"apad=pad_dur=1,atrim=0:{total:.2f},afade=t=out:st={total - 2:.2f}:d=2[o]", "-map", "[o]", "-ar", "44100", "-ac", "1", "-b:a", "192k", tmp])
    return f
def bgm_title(tmp):
    spec = importlib.util.spec_from_file_location("tybgm", os.path.expanduser("~/larch-taoyuan/bgm.py"))
    B = importlib.util.module_from_spec(spec); spec.loader.exec_module(B)
    src = os.path.join(R, "audio/raw/bgm_home.mp3")
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", src], capture_output=True, text=True).stdout)
    B.LEN = min(90, int(dur) - 4); B.LUFS = -22.0
    s = max(0.0, B.find_start(src)); B.make(src, s, tmp)

F = {
    "mew_ask":      (cand("mew_ask", "a"),         -16, "b_night",     "空屋夜裡，聽到腳步聲輕叫一聲", ["754586"]),
    "meitan_low":   (cand("meitan_low", "a"),      -16, "b_night",     "煤炭陪坐時的低喉音", ["241857"]),
    "shelter":      (shelter,                      -18, "c_noise",     "收容所的聲音", ["479628", "242754", "814881"]),
    "purr":         (cand("purr", "e"),            -14, "c_sniff",     "第三次聞一下，好久沒有的呼嚕", ["149487"]),
    "cry":          (cry,                          -16, "c_emptycage", "煤炭不見了，一直叫到沒有聲音", ["506723"]),
    "mew_reply":    (cand("mew_reply", "c"),       -16, "d_name",      "被叫「豆花」時回應一聲", ["866536"]),
    "purr_soft":    (cand("purr_soft", "e"),       -15, "e_lap",       "新家半夜，睡在腳邊的輕呼嚕", ["149487"]),
    "thunder_old":  (thun("thunder_old", "b"),     -15, "a_thunder",   "舊家打雷", ["534023"]),
    "thunder_old2": (thun("thunder_old2", "a"),    -15, "a_thunder",   "舊家打雷第二聲", ["717907"]),
    "thunder_new":  (thun("thunder_new", "a"),     -15, "e_night",     "新家打雷", ["574412"]),
    "thunder_roll": (thun("thunder_roll", "a"),    -19, "e_night",     "雷又響了（遠雷）", ["581124"]),
    "thunder_long": (long_thunder(2.5, True),      -15, "a_thunder",   "舊家「雷一直響」", ["574412", "505113"]),
    "thunder_long2": (long_thunder(3.4, False),    -15, "e_thunder",   "新家「雷一直響」", ["574412", "505113"]),
    "footsteps":    (plain("505832", 2.4, 4.0, 0.05, 1.0), -18, "a_carrier", "大人提著籠子往門口走", ["505832"]),
    "knock":        (plain("553297", 0.0, 1.6, 0.01, 0.3), -17, "b_rescue",  "門開之前的敲門聲", ["553297"]),
    "heartbeat":    (plain("551437", 0.0, 3.6, 0.1, 0.8, hp=30), -17, "d_carried", "整個箱子被抱起來時的心跳", ["551437"]),
    "bgm_title":    (bgm_title,                    None, "title",      "標題畫面配樂", []),
}

def cover(cg, path):
    from PIL import Image
    im = Image.open(os.path.join(R, "art/web", cg + ".webp")).convert("RGB"); w, h = im.size; s = min(w, h)
    im.crop(((w - s) // 2, (h - s) // 2, (w + s) // 2, (h + s) // 2)).resize((500, 500)).save(path, quality=85)

def tag_cover(src_mp3, out, cg, title, ids):
    cj = os.path.join(TMP, cg + ".jpg"); cover(cg, cj)
    who = "、".join(SRC[i]["author"] for i in ids) if ids else "林亞澤（AI 配樂）"
    url = " ".join(SRC[i]["page"] for i in ids) + (" CC0 1.0" if ids else "")
    ff(["-i", src_mp3, "-i", cj, "-map", "0:a", "-map", "1:v", "-c:a", "copy", "-c:v", "mjpeg", "-disposition:v", "attached_pic", "-id3v2_version", "3",
        "-metadata:s:v", "title=Album cover", "-metadata", f"title={title}", "-metadata", f"artist={who}",
        "-metadata", "album=第一個上車的是我", "-metadata", f"comment={url}", out])

def level(tmp, target, out):
    """純增益到目標；增益後真峰值會超過 -1.5 dBTP 時才加限制器（上限 0.75≈-2.5 dBFS，留給取樣間峰值）。
    限制器會吃掉一點響度，所以量了再補，最多四輪；每輪都從同一個剪好的檔算，不疊處理。"""
    g = target - seg(tmp); _, _, tp, _ = loud(tmp)
    for _ in range(4):
        chain = f"volume={g:.2f}dB" + (",alimiter=limit=0.75:attack=1:release=60:level=disabled" if tp + g > -1.5 else "")
        ff(["-i", tmp, "-af", chain, "-ar", "44100", "-ac", "1", "-b:a", "192k", out])
        miss = target - seg(out)
        if abs(miss) < 0.4: break
        g += miss

def build(name):
    how, target, cg, title, ids = F[name]
    raw = os.path.join(TMP, name + ".raw.mp3"); lev = os.path.join(TMP, name + ".lev.mp3")
    how(raw)
    if target is None: shutil.copy(raw, lev)
    else: level(raw, target, lev)
    out = os.path.join(OUT, ("bgm-" if name.startswith("bgm") else "sfx-") + name + ".mp3")
    tag_cover(lev, out, cg, title, ids)
    for p in (raw, lev): os.remove(p)
    return out

if __name__ == "__main__":
    names = sys.argv[1:] or list(F)
    for n in names:
        o = build(n); I, S, tp, d = loud(o)
        print(f"{n:14s} 整合 {I:6.1f}  短期最大 {S:6.1f}  真峰值 {tp:5.1f}  {d:4.1f}s", flush=True)
