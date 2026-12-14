#!/usr/bin/env python3
"""《第一個上車的是我》素材的 jsDelivr 網址（照 ~/larch-chayu/tools/assets.py 的做法）。預設只乾跑，不打 tag、不推。

  python3 tools/cdn.py                 乾跑：分組、算每組的 git tree 雜湊與 tag 名，寫 vn/cdn.json（素材本機路徑 → jsDelivr 網址）
  python3 tools/cdn.py --publish       公開 repo 建好、亞澤點頭後才用：每組建一個孤兒 commit＋tag、推到 origin、warm() 每個網址都 200 才算完成
  python3 vn/build.py --remote --cdn   用 vn/cdn.json 的網址取代 Larch 媒體庫網址（見 docs/cdn.md）

分組：CG 依幕（cg-a 舊家、cg-b 空屋、cg-c 收容所、cg-d 被選中、cg-e 新家、cg-f 一年後、cg-end 片尾與標題）、ui 介面零件、bgm 配樂、sfx 音效。
tag 名 assets-<組>-<tree 雜湊前 10 碼>：內容沒變 tag 就不變，變了就是新 tag，舊網址照樣可用（不刪舊 tag）。
jsDelivr 單一 repo 版本上限 50 MB，每組上限設 48 MiB，超過自動切成 -a、-b…
from cdn import A; A("art/web/a_boxes.webp") → 網址（要先跑過乾跑產生 vn/cdn.json）"""
import argparse, hashlib, json, os, pathlib, subprocess, tempfile
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

ROOT = pathlib.Path(__file__).resolve().parent.parent
REPO = "yazelin/larch-box-cat"
CDN = f"https://cdn.jsdelivr.net/gh/{REPO}"
LIMIT = 48 * 1024 * 1024
MANIFEST = ROOT / "vn/cdn.json"
IMG_MAX = 250 * 1024


def collect():
    groups = {}
    for p in sorted((ROOT / "art/web").glob("*.webp")):
        n = p.stem
        if n.endswith("_ref"): continue           # 定裝參考圖不上線
        g = "cg-" + (n[0] if n[0] in "abcdefx" and n[1] == "_" else "end")
        groups.setdefault(g, []).append(p)
    groups["ui"] = sorted((ROOT / "art/ui/web").glob("*.webp"))
    groups["bgm"] = sorted((ROOT / "audio/out").glob("bgm-*.mp3"))
    groups["sfx"] = sorted((ROOT / "audio/out").glob("sfx-*.mp3"))
    bad = [f"{p.relative_to(ROOT)} {p.stat().st_size // 1024} KB" for ps in groups.values() for p in ps
           if p.suffix == ".webp" and p.stat().st_size > IMG_MAX]
    if bad: raise SystemExit("擋關：圖超過 250 KB\n" + "\n".join(bad))
    return {k: [p.relative_to(ROOT).as_posix() for p in v] for k, v in groups.items() if v}


def split(name, paths):
    out, cur, size = [], [], 0
    for p in paths:
        s = (ROOT / p).stat().st_size
        if cur and size + s > LIMIT: out.append(cur); cur, size = [], 0
        cur.append(p); size += s
    if cur: out.append(cur)
    return {name: out[0]} if len(out) == 1 else {f"{name}-{chr(97 + i)}": b for i, b in enumerate(out)}


def blob(data): return hashlib.sha1(b"blob %d\0" % len(data) + data).digest()


def tree_hash(paths):
    """不寫 .git，用 Git tree 的序列化規則算出跟 git write-tree 一樣的雜湊。"""
    root = {}
    for rel in paths:
        parts = pathlib.PurePosixPath(rel).parts; cur = root
        for d in parts[:-1]: cur = cur.setdefault(d, {})
        cur[parts[-1]] = blob((ROOT / rel).read_bytes())
    def write(node):
        ents = []
        for name, v in node.items():
            if isinstance(v, dict): ents.append((name.encode() + b"/", b"40000 " + name.encode() + b"\0" + write(v)))
            else: ents.append((name.encode(), b"100644 " + name.encode() + b"\0" + v))
        body = b"".join(e for _, e in sorted(ents))
        return hashlib.sha1(b"tree %d\0" % len(body) + body).digest()
    return write(root).hex()


def plan():
    groups = {}
    for name, paths in collect().items(): groups.update(split(name, paths))
    docs, assets = [], {}
    for name, paths in sorted(groups.items()):
        th = tree_hash(paths); tag = f"assets-{name}-{th[:10]}"
        size = sum((ROOT / p).stat().st_size for p in paths)
        for p in paths: assets[p] = f"{CDN}@{tag}/{p}"
        docs.append({"name": name, "tag": tag, "tree": th, "files": paths, "bytes": size})
    return {"repo": REPO, "dryRun": True, "groups": docs, "assets": assets}


def A(path):
    """素材本機路徑（repo 相對，例如 art/web/a_boxes.webp）→ jsDelivr 網址。"""
    m = json.loads(MANIFEST.read_text(encoding="utf-8"))
    return m["assets"][path]


def git(*a, env=None, inp=None):
    r = subprocess.run(["git", "-C", str(ROOT), *a], check=True, capture_output=True, env=env, input=inp)
    return r.stdout.decode().strip()


def orphan_tag(g):
    with tempfile.TemporaryDirectory() as d:
        env = {**os.environ, "GIT_INDEX_FILE": os.path.join(d, "index")}
        git("read-tree", "--empty", env=env)
        for p in g["files"]: git("add", "-f", "--", p, env=env)
        tree = git("write-tree", env=env)
        if tree != g["tree"]: raise SystemExit(f"{g['name']}：git tree {tree} 跟乾跑算的 {g['tree']} 不同")
    commit = git("commit-tree", tree, "-m", f"素材 {g['name']}（{len(g['files'])} 個檔）")
    n, size = tree_size(commit)
    if size >= LIMIT: raise SystemExit(f"{g['name']}：tree 實際 {size / 1048576:.2f} MiB，超過 48 MiB，不推")
    git("tag", g["tag"], commit)


def tree_size(ref):
    """用 git ls-tree -r -l 加總 ref 整個 tree 的檔案大小（jsDelivr 看的就是這個版本的全部檔案）。"""
    n = size = 0
    for line in git("ls-tree", "-r", "-l", ref).splitlines():
        f = line.split(None, 4)
        if f[1] == "blob": n += 1; size += int(f[3])
    return n, size


def warm(urls):
    """逐一 GET，全部 200 才算過；推 Larch 之前一定要先過這關。"""
    bad = []
    for u in urls:
        try:
            with urlopen(Request(u, headers={"User-Agent": "larch-box-cat-warm/1.0"}), timeout=30) as r:
                head = r.read(512)
                if r.status != 200: bad.append((u, r.status))
                elif b"exceeded" in head.lower() or r.headers.get_content_type() in ("text/html", "text/plain"):
                    bad.append((u, "回應不是素材：" + head[:120].decode("utf-8", "replace")))
        except HTTPError as e:
            body = e.read(300).decode("utf-8", "replace")
            bad.append((u, f"{e.code}{'（Package size exceeded）' if 'exceeded' in body.lower() else ''} {body[:120]}"))
        except (URLError, TimeoutError, OSError) as e: bad.append((u, str(e)))
    if bad: raise SystemExit("暖機失敗：\n" + "\n".join(f"{u} {s}" for u, s in bad))
    print("暖機完成，", len(urls), "個網址都是 200")


def publish(m):
    for g in m["groups"]:
        if not git("tag", "-l", g["tag"]): orphan_tag(g)
        g["treeFiles"], g["treeBytes"] = tree_size(g["tag"])
        if g["treeBytes"] >= LIMIT: raise SystemExit(f"{g['tag']} tree {g['treeBytes'] / 1048576:.2f} MiB，超過 48 MiB")
        if not git("ls-remote", "--tags", "origin", g["tag"]): git("push", "-q", "origin", f"refs/tags/{g['tag']}")
    warm(list(m["assets"].values()))
    m["dryRun"] = False
    print("| tag | 檔案數 | 總 MB | warm |\n|---|---|---|---|")
    for g in m["groups"]: print(f"| {g['tag']} | {g['treeFiles']} | {g['treeBytes'] / 1e6:.2f} | {len(g['files'])} 個網址全 200 |")
    n, size = tree_size("main"); print(f"| main（不給 jsDelivr 引用） | {n} | {size / 1e6:.2f} | 不 warm |")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--publish", action="store_true"); a = ap.parse_args()
    m = plan()
    if a.publish: publish(m)
    MANIFEST.write_text(json.dumps(m, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"{'已推送' if a.publish else '乾跑'}：{len(m['groups'])} 組、{len(m['assets'])} 個檔 → {MANIFEST.relative_to(ROOT)}")
    for g in m["groups"]:
        print(f"  {g['name']:8} {len(g['files']):3} 個檔 {g['bytes'] / 1048576:6.2f} MiB  {g['tag']}")
