import json, sys, importlib.util, os, concurrent.futures as cf
spec = importlib.util.spec_from_file_location("aj", os.path.expanduser("~/larch-chayu/新版/music/agy_judge.py"))
A = importlib.util.module_from_spec(spec); spec.loader.exec_module(A)
USE = {"bgm_home": "第一幕：搬家前的家，貓在紙箱間玩，溫暖輕快、像小朋友蠟筆畫",
       "bgm_empty": "第二幕：主人搬走後的空屋，貓獨自等待，安靜孤單但溫柔",
       "bgm_shelter": "第三幕：收容所，害怕的貓躲在紙箱裡，慢慢學會信任一隻手",
       "bgm_new": "第四幕與片尾：被連同紙箱一起帶回新家、有了新名字，溫暖到想哭"}
def one(k): return k, A.judge(f"audio/out/bgm-{k}.mp3", USE[k])
with cf.ThreadPoolExecutor(2) as ex: res = dict(ex.map(one, USE))
json.dump(res, open("audio/judge.json", "w"), ensure_ascii=False, indent=1)
for k, v in res.items(): print(k, v.get("score"), v.get("mood"), "|", v.get("issues"), v.get("error", ""))
