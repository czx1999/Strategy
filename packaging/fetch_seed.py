"""下载 CI 构建所用的种子数据库（含股票名称缓存校验）。

优先读取环境变量 SEED_DB_URL；未设置时默认从当前 GitHub 仓库的
 seed-v1 Release 下载 sequoia_v2.db.gz：
  https://github.com/<owner>/<repo>/releases/download/seed-v1/sequoia_v2.db.gz

同时支持直接指向未压缩 .db 文件的 URL（按文件头魔数自动识别）。
下载完成后校验 sqlite 可读、含 stock_daily 表且行数合理，再原子替换目标文件。

用法：
    python packaging/fetch_seed.py
    SEED_DB_URL=https://example.com/sequoia_v2.db python packaging/fetch_seed.py
"""

from __future__ import annotations

import gzip
import os
import shutil
import sqlite3
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
DATA_DIR = ROOT / "data"
TARGET = DATA_DIR / "sequoia_v2.db"
DEFAULT_ASSET = "sequoia_v2.db.gz"


def _default_url() -> str:
    repo = os.environ.get("GITHUB_REPOSITORY", "").strip()
    if not repo:
        return ""
    return f"https://github.com/{repo}/releases/download/seed-v1/{DEFAULT_ASSET}"


def _download(url: str, dest: Path) -> None:
    import requests

    last_err: Exception | None = None
    for attempt in range(1, 4):
        try:
            with requests.get(url, stream=True, timeout=(15, 120)) as resp:
                if resp.status_code != 200:
                    raise RuntimeError(f"HTTP {resp.status_code}")
                total = int(resp.headers.get("Content-Length") or 0)
                done = 0
                last_pct = -10
                with open(dest, "wb") as f:
                    for chunk in resp.iter_content(chunk_size=1024 * 1024):
                        if not chunk:
                            continue
                        f.write(chunk)
                        done += len(chunk)
                        if total:
                            pct = int(done * 100 / total)
                            if pct >= last_pct + 10:
                                last_pct = pct
                                print(f"下载中 {pct}% ({done / 1048576:.0f}/{total / 1048576:.0f} MB)", flush=True)
            print(f"下载完成：{done / 1048576:.1f} MB", flush=True)
            return
        except Exception as exc:  # noqa: BLE001
            last_err = exc
            print(f"下载失败（第 {attempt}/3 次）：{type(exc).__name__}: {exc}", flush=True)
            if attempt < 3:
                time.sleep(3 * attempt)
    raise RuntimeError(f"无法下载种子数据库：{last_err}")


def _is_gzip(path: Path) -> bool:
    with open(path, "rb") as f:
        return f.read(2) == b"\x1f\x8b"


def _decompress(src: Path, dest: Path) -> None:
    with gzip.open(src, "rb") as fin, open(dest, "wb") as fout:
        shutil.copyfileobj(fin, fout, length=1024 * 1024)


def _verify(db: Path) -> None:
    if not db.exists():
        raise RuntimeError("解压后未找到 sequoia_v2.db")
    size_mb = db.stat().st_size / 1048576
    if size_mb < 50:
        raise RuntimeError(f"数据库体积异常：{size_mb:.1f} MB")
    conn = sqlite3.connect(str(db))
    try:
        row = conn.execute("SELECT COUNT(*), MAX(date) FROM stock_daily").fetchone()
    finally:
        conn.close()
    rows, latest = int(row[0] or 0), row[1]
    if rows < 100_000 or not latest:
        raise RuntimeError(f"数据库内容异常：{rows} 行，最新日期 {latest}")
    print(f"种子数据库校验通过：{rows} 行，最新数据日 {latest}，{size_mb:.1f} MB", flush=True)


def main() -> int:
    url = os.environ.get("SEED_DB_URL", "").strip() or _default_url()
    if not url:
        print(
            "未设置 SEED_DB_URL，且缺少 GITHUB_REPOSITORY 环境变量，无法确定种子数据库下载地址。",
            file=sys.stderr,
        )
        return 1
    print(f"种子数据库地址：{url}", flush=True)

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    names = DATA_DIR / "stock_names.csv"
    if not names.exists():
        print("错误：缺少 data/stock_names.csv，请确认已随仓库提交。", file=sys.stderr)
        return 1

    tmp_download = DATA_DIR / "sequoia_v2.download"
    tmp_db = DATA_DIR / "sequoia_v2.db.part"
    try:
        _download(url, tmp_download)
        if _is_gzip(tmp_download):
            print("检测到 gzip 压缩包，正在解压…", flush=True)
            _decompress(tmp_download, tmp_db)
        else:
            shutil.copyfile(tmp_download, tmp_db)
        _verify(tmp_db)
        tmp_db.replace(TARGET)
        print(f"种子数据库已就绪：{TARGET}", flush=True)
    finally:
        for p in (tmp_download, tmp_db):
            try:
                if p.exists():
                    p.unlink()
            except OSError:
                pass
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
