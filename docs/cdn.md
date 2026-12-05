# 素材走 jsDelivr

照《夜後明月》（~/larch-chayu/tools/assets.py）的做法：公開 repo `yazelin/larch-box-cat` 每組素材打一個孤兒 tag，網址用 `https://cdn.jsdelivr.net/gh/yazelin/larch-box-cat@<tag>/<路徑>`。

## 為什麼用孤兒 tag
- jsDelivr 對單一 repo 版本有 50 MB 上限，超過就整個 403。每組只放一部分素材（上限設 48 MiB），各自一個 tag，就不會撞到。
- tag 名是 `assets-<組>-<tree 雜湊前 10 碼>`：內容沒變，tag 不變，網址也不變；換了圖就是新 tag，舊網址照樣能用，玩到一半的人不會壞圖。
- 孤兒 commit 只含該組素材，不帶程式碼與歷史。

## 分組
cg-a 舊家、cg-b 空屋、cg-c 收容所、cg-d 被選中、cg-e 新家、cg-f 一年後、cg-end 標題與片尾、ui 介面零件、bgm 配樂、sfx 音效。定裝參考圖（*_ref）不上線。超過 250 KB 的圖會被擋下。

## 步驟
1. `python3 tools/cdn.py`：乾跑，算每組的 tree 雜湊與 tag 名，寫 `vn/cdn.json`，什麼都不推。
2. 公開 repo 建好、亞澤點頭後：`python3 tools/cdn.py --publish`。每組建孤兒 commit＋tag、推到 origin，再逐一 GET 每個網址（warm），全部 200 才算完成。
3. `python3 vn/build.py --remote --cdn`：CG、配樂、音效換成 jsDelivr 網址，輸出 vn/project_remote.json，再照平常推私人專案、雲端通關。
4. 公開站的圖目前從 `site/dist/img/` 自己帶，跟 jsDelivr 無關；要改成 jsDelivr 只需在 site/build.py 用 `cdn.A("art/web/<名>.webp")`。

## 不要做
- 不要刪舊 tag，已經在玩的存檔與快取還會用到舊網址。
- warm 沒全部 200 之前，不推 Larch。
