#!/usr/bin/env python3
"""用 agy 實際聽 audio/sfx_cand/*.mp3：先盲測（不給用途，從選項認聲音），再給用途評分（真不真、情緒對不對）。
結果寫 audio/sfx_cand/scores.json。agy_judge 沿用 ~/larch-chayu/新版/music/agy_judge.py。
用法：python3 tools/sfx_judge.py [檔名…]"""
import json, os, sys, concurrent.futures as cf
sys.path.insert(0, os.path.expanduser("~/larch-chayu/新版/music"))
from agy_judge import identify, MODEL
import re, shutil, subprocess, tempfile, pathlib
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); D = os.path.join(R, "audio/sfx_cand")
CHOICES = ["一聲貓叫", "連續好幾聲貓叫", "貓呼嚕聲", "貓的低沉喉音或顫音", "狗叫和環境雜音", "鳥叫", "人聲", "其他"]
USE = {
    "mew_ask": "被留在空屋的橘貓，夜裡聽到樓梯有腳步聲，以為主人回來，輕輕叫一聲，像在問「是妳嗎？」。要輕、短、帶疑問，不能兇。",
    "meitan_low": "很老的黑貓煤炭，夜裡安靜走過來坐在小橘貓旁邊陪她，喉嚨發出很低、很輕的一點聲音（老貓的低喉音），不叫。要溫柔、低沉、很小聲。",
    "cry": "收容所裡，橘貓發現隔壁的老貓煤炭不見了，一直叫，叫到沒有聲音：一聲比一聲啞、一聲比一聲小，最後幾乎沒聲音。要真實、讓人難過。",
    "shelter": "動物收容所的環境聲：遠處的狗叫、別的貓叫、有人用水沖地板、鐵門關上。橘貓剛被送來，很害怕。要真實、有點吵但不刺耳。",
    "purr": "全劇最重要的聲音：受傷很久的橘貓第一次信任志工，用臉頰碰她的手，發出好久沒有的呼嚕聲。要溫暖、真實、清楚聽得出是呼嚕。",
    "mew_reply": "新主人幫貓取名「豆花」，叫了兩次，貓第一次短短回應一聲。要短、輕、像在回答，不能兇、不能哀號。",
    "purr_soft": "新家，半夜貓睡在新主人腳邊，很輕很輕的呼嚕，安心、快睡著。要柔、小聲、平穩。",
}
def judge(path, use, timeout=300):
    """音效專用評分：不說是配樂、不問歌手歌詞（agy_judge.judge 的配樂提問會讓 agy 把貓叫聽成抒情歌）。"""
    with tempfile.TemporaryDirectory(prefix="agysfx_") as d:
        shutil.copy(path, pathlib.Path(d) / "clip.mp3")
        prompt = ("請用檢視檔案的工具直接聽這個資料夾裡的 clip.mp3（不要執行任何指令、不要開其他檔案）。"
                  '如果你沒辦法聽音檔，就只輸出 {"error":"cannot listen"}，不要猜。\n'
                  f"這是一段視覺小說的「音效」候選（不是配樂，沒有旋律是正常的）。用途：{use}\n"
                  "只根據實際聽到的聲音回答，用正體中文，最後只輸出一段 JSON（不要加程式碼區塊標記）："
                  '{"score":0到10的整數（真實度與情緒是否符合用途）,"real":0到10的整數（聽起來像真實錄音的程度）,'
                  '"heard":"實際聽到什麼聲音、幾聲、怎麼變化（一句）","mood":"聽起來的情緒","issues":"問題（沒有就空字串）","reason":"一句話"}')
        for _ in range(3):
            r = subprocess.run(["agy", "-p", prompt, "--model", MODEL, "--print-timeout", f"{timeout - 20}s", "--output-format", "json"],
                               cwd=d, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=timeout)
            try: text = json.loads(r.stdout).get("response") or ""
            except json.JSONDecodeError: text = r.stdout
            if re.search(r"RESOURCE_EXHAUSTED|quota|429", (r.stdout + r.stderr)[-2000:], re.I): return {"error": "quota"}
            m = re.search(r"\{.*\}", text, re.S)
            if m:
                try: return json.loads(m.group(0))
                except json.JSONDecodeError: pass
        return {"error": "agy 沒有回 JSON"}

def run(f):
    use = f.rsplit("_", 1)[0]; p = os.path.join(D, f)
    return f, {"blind": identify(p, CHOICES), "judge": judge(p, USE[use])}
if __name__ == "__main__":
    out_p = os.path.join(D, "scores.json"); out = json.load(open(out_p)) if os.path.exists(out_p) else {}
    files = sys.argv[1:] or sorted(f for f in os.listdir(D) if f.endswith(".mp3"))
    with cf.ThreadPoolExecutor(3) as ex:
        for f, r in ex.map(run, files):
            out[f] = r; json.dump(out, open(out_p, "w"), ensure_ascii=False, indent=1)
            b, j = r["blind"], r["judge"]; print(f, "盲測:", b.get("guess"), b.get("confidence"), "| 分數:", j.get("score"), "真實:", j.get("real"), "|", j.get("heard"), "|", j.get("issues") or j.get("error", ""), flush=True)
