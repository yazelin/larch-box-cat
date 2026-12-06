#!/usr/bin/env python3
"""打雷錄音客觀量測（agy 負控制沒過，不用它評分）：python3 tools/sfx_measure.py <mp3>…
欄位：主雷時間 t、峰值 dBFS、削波比例（|x|≥0.995）、底噪（50ms RMS 最低兩成的中位數）、起音 ms（主雷前 -20 dB→峰值）、
低頻占比（主雷起 6 秒內 20–200 Hz 能量）、雨聲指標（主雷前後安靜段 >4 kHz 能量占比）、殘響秒數（峰值後掉到底噪 +6 dB 以內）。"""
import subprocess, sys, json, numpy as np
SR = 22050
def load(p):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True).stdout
    return np.frombuffer(raw, np.float32)
def db(x): return 20 * np.log10(max(x, 1e-9))
def band(seg, lo, hi):
    S = np.abs(np.fft.rfft(seg)) ** 2; f = np.fft.rfftfreq(len(seg), 1 / SR); return S[(f >= lo) & (f < hi)].sum() / max(S.sum(), 1e-12)
def measure(p):
    x = load(p); w = int(.05 * SR); n = len(x) // w
    rms = np.sqrt((x[:n * w].reshape(n, w) ** 2).mean(1) + 1e-12)
    k = int(rms.argmax()); t = k * .05; pk = np.abs(x).max()
    floor = np.median(np.sort(rms)[: max(1, n // 5)])
    j = k
    while j > 0 and rms[j] > rms[k] / 10: j -= 1
    attack = (k - j) * 50
    seg = x[max(0, int((t - .3) * SR)): int((t + 6) * SR)]
    quiet = np.concatenate([x[i * w:(i + 1) * w] for i in np.argsort(rms)[: max(1, n // 5)]])
    m = k
    while m < n - 1 and rms[m] > floor * 2: m += 1
    return {"t": round(t, 2), "peak": round(db(pk), 1), "clip%": round(100 * (np.abs(x) >= .995).mean(), 3), "floor": round(db(floor), 1),
            "attack_ms": attack, "lf%": round(100 * band(seg, 20, 200), 1), "rain%": round(100 * band(quiet, 4000, 11000), 1),
            "tail_s": round((m - k) * .05, 1), "len": round(len(x) / SR, 1)}
if __name__ == "__main__":
    out = {}
    for p in sys.argv[1:]:
        out[p] = measure(p); print(p.split("/")[-1], out[p])
