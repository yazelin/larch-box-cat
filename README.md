# 第一個上車的是我

一隻貓，從一個紙箱，搬到另一個紙箱。

Larch 第五屆創作者挑戰《搬家》的參賽作品，一部約 26 分鐘的視覺小說。主角是一隻橘貓，故事用她的眼睛講兩次搬家：第一次，一家人搬走時她被留在空屋；第二次，她在收容所的紙箱裡被一個新主人選中，連箱子一起帶回家。劇情改編自真實新聞，結尾附上全國收容數字和認養管道。1.1 版起，全黑畫面可以選「如果那天早上……」走另一條 If Bad End 分支（[更新紀錄](CHANGELOG.md)）。

- 在 Larch 玩：https://yazelin-box-cat.larch.games
- 公開站（劇情介紹、製作手記、真實來源）：https://yazelin.github.io/larch-box-cat/

## 改編自哪些新聞

每一則來源的網址和原文內容都列在 [docs/sources.md](docs/sources.md)，片尾和公開站只從這份取。主要的三則：

- 新北土城：房客搬走時只帶走品種貓，把兩隻混種貓留在屋裡（獨家報導、工商時報，2026-07-07）。
- 貓咪 Lucky 被留下後一直在原來的家門口等，靠門縫下的食物撐到被救援（聯合新聞網寵物部落，2026-05-06）。
- 美國邁阿密：老貓被裝在運輸籠裡留在收容所門口，籠子上貼著手寫紙條。

## 怎麼 build

需要 Python 3、ffmpeg、Pillow；通關測試要 Node 與 Playwright。

```bash
python3 vn/build.py                 # script/script.md → vn/project.json（本機預覽用）
python3 vn/check.py                 # 檢查卡片、連線、缺素材
python3 tools/cdn.py                # 乾跑：素材分組、算 jsDelivr 孤兒 tag（見 docs/cdn.md）
python3 vn/build.py --remote --cdn  # 素材換成 jsDelivr 網址，輸出 vn/project_remote.json
python3 site/build.py               # 公開站 → site/dist/
```

劇本格式見 [docs/script-format.md](docs/script-format.md)。推上 Larch（`vn/push.py`）要作者自己的 Larch 金鑰，金鑰放在 repo 外，不進版本庫。

資料夾：

| 路徑 | 內容 |
|---|---|
| `script/` | 劇本 |
| `vn/` | 劇本轉 Larch 專案、介面（`vn/ui/`）、通關測試（`vn/test/`） |
| `art/web/`、`art/ui/web/` | 遊戲與公開站用的 CG、介面零件（WebP） |
| `audio/out/` | 配樂與音效成品（mp3，已嵌封面） |
| `tools/` | 素材處理、響度、jsDelivr、配樂與音效剪輯 |
| `site/` | 公開站原始檔 |
| `docs/` | 設計文件、來源、jsDelivr 做法 |

## 素材與音效出處

- 劇本、CG、介面零件：林亞澤決定方向、選每一版，Claude 寫稿與產圖。圖是 AI 生成的。
- 配樂：AI 生成，剪成循環、響度統一到 -16 LUFS（`tools/music.py`）。
- 音效：貓叫、呼嚕、收容所、打雷、腳步、敲門、心跳都是 Freesound 上授權寫明 CC0 的真實錄音。每一個的作者、原始網址和剪法列在 [docs/sources.md](docs/sources.md)「音效出處」，剪輯與響度在 `tools/sfx_make.py`、`tools/sfx_final.py`。

## 授權

見 [LICENSE.md](LICENSE.md)：劇本、圖、配樂採 CC BY-NC 4.0，程式碼採 MIT，Freesound 音效維持原本的 CC0。

想養貓，可以先到[農業部動物保護資訊網](https://animal.moa.gov.tw/Frontend/AdoptSearch/AdoptInfo)找離你最近的公立收容所。
