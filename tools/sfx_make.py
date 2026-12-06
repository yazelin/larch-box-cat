#!/usr/bin/env python3
"""貓叫與收容所音效：從 audio/sfx_raw/（Freesound CC0 試聽檔，只當資料讀，不進版本庫）剪成候選 audio/sfx_cand/<用途>_<版>.mp3。
  python3 tools/sfx_make.py            產所有候選，量長度與響度寫 audio/sfx_cand/cands.json
後製一律：單聲道 44.1 kHz、80 Hz 高通、頭尾淡入淡出（不硬切）、響度對齊（持續聲 -20 LUFS、輕呼嚕 -26 LUFS、短叫聲峰值 -3 dBFS）。
出處（作者、頁面、授權）在 audio/sfx_raw/sources.json，選定後抄進 docs/sources.md 的「音效出處」。"""
import json, os, subprocess
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW, OUT = os.path.join(R, "audio/sfx_raw"), os.path.join(R, "audio/sfx_cand")
os.makedirs(OUT, exist_ok=True)

# 用途 → 候選：(來源 Freesound id, 起點秒, 長度秒, 淡入, 淡出, 響度模式)
CANDS = {
    "mew_ask":   {"a": ("754586", 0.05, 1.45, .03, .35, "peak"), "b": ("866536", 0, 1.0, .02, .3, "peak"), "c": ("825631", 0, 1.2, .02, .3, "peak")},
    "meitan_low": {"a": ("241857", 0.0, 2.6, .15, .8, "soft"), "b": ("850104", 0, 1.0, .05, .3, "soft"), "c": ("241857", 20.0, 2.6, .15, .8, "soft")},
    "purr":      {"a": ("220949", 4.0, 6.0, .6, 1.5, "loud"), "b": ("593609", 0.5, 6.0, .6, 1.5, "loud"), "c": ("364893", 12.0, 6.0, .6, 1.5, "loud"),
                  "d": ("424355", 10.0, 6.0, .6, 1.5, "loud"), "e": ("149487", 5.0, 6.0, .6, 1.5, "loud"), "f": ("543899", 30.0, 6.0, .6, 1.5, "loud"),
                  "g": ("779220", 1.0, 6.0, .6, 1.5, "loud"), "h": ("621006", 10.0, 6.0, .6, 1.5, "loud")},
    "mew_reply": {"a": ("448018", 0, 0.7, .01, .2, "peak"), "b": ("763906", 0.65, 1.05, .02, .3, "peak"), "c": ("866536", 0, 1.0, .02, .3, "peak")},
    "purr_soft": {"a": ("509524", 1.5, 6.0, .8, 2.0, "soft"), "b": ("364893", 0.0, 6.0, .8, 2.0, "soft"), "c": ("220949", 20.0, 6.0, .8, 2.0, "soft"),
                  "d": ("424355", 30.0, 6.0, .8, 2.0, "soft"), "e": ("149487", 30.0, 6.0, .8, 2.0, "soft"), "f": ("543899", 10.0, 6.0, .8, 2.0, "soft")},
}
LOUD = {"loud": "loudnorm=I=-20:TP=-2:LRA=11", "soft": "loudnorm=I=-26:TP=-6:LRA=11",
        # 呼嚕能量在低頻，同樣 LUFS 聽起來比貓叫小：第三次聞 -16、結尾睡著的輕呼嚕 -18（12-06 亞澤試玩說太小）
        "purr": "loudnorm=I=-16:TP=-1.5:LRA=11", "purr_soft": "loudnorm=I=-18:TP=-2:LRA=11"}

def ff(args): subprocess.run(["ffmpeg", "-v", "error", "-y", *args], check=True)
def src(i): return os.path.join(RAW, f"fs{i}.mp3")
def peak_norm(path, target=-3.0):
    r = subprocess.run(["ffmpeg", "-i", path, "-af", "volumedetect", "-f", "null", "-"], capture_output=True, text=True).stderr
    mx = float(r.split("max_volume:")[1].split("dB")[0]); return f"volume={target - mx:.2f}dB"

def simple(name, i, ss, t, fi, fo, mode):
    out = os.path.join(OUT, name + ".mp3"); tmp = out + ".wav"
    hp = 60 if name.startswith("purr") else 80   # 呼嚕：切 60 Hz 以下的轟聲，脈動與 60 Hz 以上的泛音留著，比 20 Hz 聽得清楚
    if name.startswith("purr_soft"): mode = "purr_soft"
    elif name.startswith("purr"): mode = "purr"
    chain = f"highpass=f={hp},afade=t=in:d={fi:.3f},afade=t=out:st={t - fo:.3f}:d={fo:.3f}"
    ff(["-ss", str(ss), "-t", str(t), "-i", src(i), "-ac", "1", "-ar", "44100", "-af", chain, tmp])
    ff(["-i", tmp, "-af", peak_norm(tmp) if mode == "peak" else LOUD[mode], "-ar", "44100", "-ac", "1", "-b:a", "128k", out]); os.remove(tmp)

def cry(name, i, cuts):
    """一直叫、叫到沒有聲音：同一串真實貓叫，逐聲小聲、逐聲把高頻收掉（越叫越啞）、最後一聲只剩氣音。"""
    out = os.path.join(OUT, name + ".mp3"); parts = []
    n = len(cuts)
    for k, (ss, t) in enumerate(cuts):
        p = out + f".{k}.wav"; lp = int(7000 * (0.55 ** k)) + 900; vol = -2.5 * k
        breath = ",highpass=f=1200,volume=-6dB" if k == n - 1 else ""
        ff(["-ss", str(ss), "-t", str(t), "-i", src(i), "-ac", "1", "-ar", "44100",
            "-af", f"highpass=f=80,lowpass=f={lp},volume={vol}dB{breath},afade=t=in:d=0.03,afade=t=out:st={t - .15:.3f}:d=0.15,apad=pad_dur=0.45", p])
        parts.append(p)
    lst = out + ".txt"; open(lst, "w").write("".join(f"file '{p}'\n" for p in parts))
    tmp = out + ".wav"; ff(["-f", "concat", "-safe", "0", "-i", lst, tmp])
    ff(["-i", tmp, "-af", "loudnorm=I=-20:TP=-2:LRA=11", "-b:a", "128k", out])
    for p in parts + [lst, tmp]: os.remove(p)

def thunder(name, i, ss, t, mode):
    """打雷：從主雷起音前 0.15 秒開始，淡入 0.05 秒（不爆音）、最後 2 秒淡出（殘響自然收掉，不硬切）。
    近雷 -18 LUFS、遠處滾雷 -27 LUFS；高通 30 Hz 只去直流與風切，雷的低頻滾動保留。"""
    out = os.path.join(OUT, name + ".mp3"); tmp = out + ".wav"
    ff(["-ss", f"{ss:.2f}", "-t", str(t), "-i", src(i), "-ac", "1", "-ar", "44100",
        "-af", f"highpass=f=30,afade=t=in:d=0.05,afade=t=out:st={t - 2:.2f}:d=2", tmp])
    I, TP = (-18, -1.5) if mode == "near" else (-22, -4)   # 遠雷 -27 跟配樂一起播聽不到（12-06），調到 -22，仍比近雷小
    ff(["-i", tmp, "-af", f"loudnorm=I={I}:TP={TP}:LRA=14", "-ar", "44100", "-ac", "1", "-b:a", "160k", out]); os.remove(tmp)

# 打雷候選：(來源 id, 起點秒＝主雷起音前 0.15 秒, 長度秒, 近/遠)，起點由 tools/sfx_measure.py 量的主雷時間與起音推回
THUNDER = {
    "thunder_old": {"a": ("760215", 0.65, 6, "near"), "b": ("534023", 0.65, 6, "near"), "c": ("717907", 0.40, 6, "near"), "d": ("574416", 2.65, 6, "near")},
    "thunder_new": {"a": ("574412", 2.10, 6, "near"), "b": ("505113", 0.55, 6, "near"), "c": ("732989", 0.80, 6, "near"), "d": ("717907", 0.40, 6, "near")},
    "thunder_old2": {"a": ("717907", 0.75, 6, "near")},   # 舊家第二聲近雷：主雷在原檔 0.9 秒，從 0.75 秒剪，裁掉開頭空白
    "thunder_roll": {"a": ("581124", 0.30, 7, "far"), "b": ("350505", 3.20, 7, "far"), "c": ("581122", 21.70, 7, "far")},
}

def shelter(name, dogs, dogs_ss, dogs_db):
    """收容所環境：遠處狗叫（低通、小聲）＋沖水＋第 3 秒一聲鐵門，8 秒，頭尾淡入淡出。"""
    out = os.path.join(OUT, name + ".mp3")
    ff(["-ss", str(dogs_ss), "-t", "8", "-i", src(dogs), "-ss", "5", "-t", "8", "-i", src("242754"), "-t", "6.3", "-i", src("814881"),
        "-filter_complex",
        f"[0]aformat=channel_layouts=mono,lowpass=f=2500,volume={dogs_db}dB[d];[1]aformat=channel_layouts=mono,volume=-16dB[w];"
        "[2]aformat=channel_layouts=mono,volume=-9dB,adelay=3000[g];[d][w][g]amix=inputs=3:normalize=0,highpass=f=80,"
        "afade=t=in:d=1,afade=t=out:st=6:d=2,loudnorm=I=-22:TP=-3:LRA=11[o]",
        "-map", "[o]", "-t", "8", "-ar", "44100", "-ac", "1", "-b:a", "128k", out])

if "--thunder" in __import__("sys").argv:
    for use, cs in THUNDER.items():
        for v, (i, ss, t, mode) in cs.items(): thunder(f"{use}_{v}", i, ss, t, mode); print(use, v)
    raise SystemExit

if __name__ == "__main__":
    for use, vs in CANDS.items():
        for v, c in vs.items(): simple(f"{use}_{v}", *c)
    cry("cry_a", "506723", [(0.1, 1.3), (1.7, 0.9), (3.0, 0.9), (4.4, 0.9), (6.3, 0.9)])
    cry("cry_b", "727795", [(0.3, 1.0), (1.6, 1.0), (2.8, 1.0), (4.0, 1.0), (5.2, 1.0)])
    shelter("shelter_a", "479628", 0.5, -10)
    shelter("shelter_b", "22973", 0.5, -14)
    info = {}
    for f in sorted(os.listdir(OUT)):
        if not f.endswith(".mp3"): continue
        p = os.path.join(OUT, f)
        d = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p], capture_output=True, text=True).stdout)
        info[f] = round(d, 2)
    json.dump(info, open(os.path.join(OUT, "cands.json"), "w"), indent=1); print(info)
