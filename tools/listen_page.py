#!/usr/bin/env python3
"""產 audio/listen.html：遊戲裡現在用的配樂與音效，照 Larch 預設播放音量（卡片配樂 0.35、標題配樂 0.7、音效 0.8）播，頁面上比的大小聲就是遊戲裡的。
  python3 tools/listen_page.py     （試聽伺服器：audio/ 底下 python3 -m http.server 5195）"""
import os, sys, html
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(R, "tools")); _a, sys.argv = sys.argv, [sys.argv[0]]
import sfx_final as S  # noqa: E402
sys.argv = _a
BGM = [("bgm_home", "舊家、新家"), ("bgm_empty", "空屋"), ("bgm_shelter", "收容所"), ("bgm_new", "新主人"), ("bgm_new_in", "片尾（開頭淡入）"), ("bgm_title", "標題畫面")]
SFX = ["thunder_old", "thunder_old2", "thunder_long", "footsteps", "mew_ask", "meitan_low", "knock", "shelter", "purr", "cry",
       "heartbeat", "mew_reply", "thunder_new", "thunder_roll", "thunder_long2", "purr_soft"]
def row(path, label, vol, kind):
    I, St, tp, d = S.loud(os.path.join(R, "audio", path))
    return (f'<div class="c"><span>{html.escape(label)}</span><audio controls preload="none" data-v="{vol}" src="{path}"></audio>'
            f'<small>整合 {I:.1f}／短期最大 {St:.1f} LUFS，峰值 {tp:.1f} dBTP，{d:.1f} 秒</small></div>')
opts = "".join(f'<option value="out/bgm-{k}.mp3" data-v="{0.7 if k == "bgm_title" else 0.35}">{k}（{t}）</option>' for k, t in BGM)
out = ['<!DOCTYPE html><html lang="zh-Hant"><meta charset="utf-8"><title>試聽：第一個上車的是我</title>',
       '<style>body{font:16px/1.6 system-ui,sans-serif;max-width:860px;margin:24px auto;padding:0 16px;background:#fbf7ef;color:#4b3424}'
       'section{background:#fff;border:2px solid #e8892b;border-radius:10px;padding:10px 14px;margin:12px 0}h2{font-size:17px;margin:0 0 6px}'
       '.c{display:flex;align-items:center;gap:10px;margin:4px 0;flex-wrap:wrap}.c span{width:230px;font-size:14px;font-weight:bold}audio{height:34px;flex:1;min-width:260px}small{width:100%;color:#8a6a50}'
       '.bar{position:sticky;top:0;background:#ffe58a;padding:8px 12px;border-radius:8px;z-index:2}</style>',
       '<h1>試聽：第一個上車的是我</h1>',
       f'<div class="bar">墊配樂比音量：<select id="b">{opts}</select> <button id="p">播放配樂</button> <button id="s">停</button><br>'
       '音量照 Larch 預設：配樂 0.35（標題 0.7）、音效 0.8，跟遊戲裡聽到的比例一樣。先放配樂，再點下面的音效。</div>',
       '<section><h2>配樂（單獨聽）</h2>' + "".join(row(f"out/bgm-{k}.mp3", f"{k}（{t}）", 0.7 if k == "bgm_title" else 0.35, "bgm") for k, t in BGM) + '</section>',
       '<section><h2>音效（照出場順序）</h2>' + "".join(row(f"out/sfx-{k}.mp3", S.F[k][3], 0.8, "sfx") for k in SFX) + '</section>',
       '<script>document.querySelectorAll("audio[data-v]").forEach(a=>{a.volume=+a.dataset.v;a.addEventListener("play",()=>a.volume=+a.dataset.v)});'
       'const bg=new Audio();bg.loop=true;p.onclick=()=>{const o=b.selectedOptions[0];bg.src=o.value;bg.volume=+o.dataset.v;bg.play()};s.onclick=()=>bg.pause();</script>']
open(os.path.join(R, "audio/listen.html"), "w", encoding="utf-8").write("\n".join(out))
print("audio/listen.html：配樂", len(BGM), "、音效", len(SFX))
