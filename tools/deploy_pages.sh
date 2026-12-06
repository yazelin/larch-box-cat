#!/usr/bin/env bash
# 公開站部署：python3 site/build.py → site/dist，speak-tw 擋關，推成孤兒分支 gh-pages（每次一個新 commit、強制覆蓋），再 curl 確認上線。
# 用法：sh tools/deploy_pages.sh ["要在首頁找到的一句話"]
# site/build.py 要讀 art/test 的試畫（不進版本庫），所以不在 GitHub Actions 上 build，一律在本機產好再推。
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
SITE="https://yazelin.github.io/larch-box-cat/"
REMOTE="https://github.com/yazelin/larch-box-cat.git"
cd "$ROOT"
python3 site/build.py
speak-tw --public site/dist
TMP="$(mktemp -d)"; trap 'rm -rf "$TMP"' EXIT
cp -r site/dist/. "$TMP/"; touch "$TMP/.nojekyll"
SRC="$(git rev-parse --short HEAD)"
(
  cd "$TMP"
  git init -q -b gh-pages
  git add -A  # 這是剛建的暫存 repo，只有 site/dist 的產物
  git -c user.name="$(git -C "$ROOT" config user.name)" -c user.email="$(git -C "$ROOT" config user.email)" \
    commit -qm "公開站（site/build.py 產出，main $SRC）

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
  git push -q -f "$REMOTE" gh-pages
)
echo "已推 gh-pages（main $SRC），等 Pages 建好…"
for i in $(seq 1 40); do
  s="$(gh api repos/yazelin/larch-box-cat/pages/builds/latest --jq .status 2>/dev/null || true)"
  [ "$s" = built ] && break; [ "$s" = errored ] && { echo "Pages 建置失敗"; exit 1; }; sleep 6
done
echo "Pages：$s"
if [ $# -ge 1 ]; then
  for i in $(seq 1 80); do  # GitHub Pages 的 CDN 照 max-age=600 快取，各節點時間不一，最多等 20 分鐘
    curl -s "$SITE?nocache=$RANDOM" | grep -qF "$1" && { echo "首頁已有：$1"; exit 0; }; sleep 15
  done
  echo "首頁還找不到：$1"; exit 1
fi
