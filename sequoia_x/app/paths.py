"""应用路径解析：开发模式直接用项目 data/，打包后使用系统用户数据目录。"""

from __future__ import annotations

import os
import shutil
import sys
from pathlib import Path

APP_NAME = "Sequoia-X"


def is_frozen() -> bool:
    """是否运行在 PyInstaller 打包后的可执行文件中。"""
    return bool(getattr(sys, "frozen", False))


def project_root() -> Path:
    """开发模式下的项目根目录。"""
    return Path(__file__).resolve().parents[2]


def resource_root() -> Path:
    """只读资源根目录（web 前端、种子数据）。"""
    if is_frozen():
        return Path(getattr(sys, "_MEIPASS", Path(sys.executable).resolve().parent))
    return project_root()


def web_dir() -> Path:
    """前端静态文件目录（开发模式与打包后位置不同）。"""
    local = Path(__file__).resolve().parent / "web"
    if local.exists():
        return local
    return resource_root() / "web"


def seed_dir() -> Path:
    """打包内置的种子数据目录（种子数据库、名称缓存、统计缓存）。"""
    return resource_root() / "seed"


def _user_data_dir() -> Path:
    """跨平台用户数据目录。"""
    override = os.environ.get("SEQUOIA_APP_DATA")
    if override:
        return Path(override).expanduser()
    home = Path.home()
    if sys.platform == "darwin":
        return home / "Library" / "Application Support" / APP_NAME
    if os.name == "nt":
        base = os.environ.get("APPDATA") or str(home / "AppData" / "Roaming")
        return Path(base) / APP_NAME
    return home / ".local" / "share" / APP_NAME


def data_dir() -> Path:
    """运行数据目录：开发模式为项目 data/，打包后为用户数据目录。"""
    if is_frozen() or os.environ.get("SEQUOIA_APP_DATA"):
        return _user_data_dir()
    return project_root() / "data"


def ensure_data_ready(log=None) -> Path:
    """确保数据目录存在并完成首次种子数据复制（仅打包模式）。"""
    target = data_dir()
    target.mkdir(parents=True, exist_ok=True)

    if not (is_frozen() or os.environ.get("SEQUOIA_APP_DATA")):
        return target

    def _emit(msg: str) -> None:
        if log:
            log(msg)
        else:
            print(msg, flush=True)

    seeds = seed_dir()
    db_dest = target / "sequoia_v2.db"
    db_src = seeds / "sequoia_v2.db"
    if not db_dest.exists() and db_src.exists():
        _emit("首次启动：正在复制初始行情数据库（约 470MB，请稍候）...")
        tmp = db_dest.with_suffix(".db.part")
        shutil.copyfile(db_src, tmp)
        tmp.replace(db_dest)
        _emit("初始行情数据库准备完成")

    names_dest = target / "stock_names.csv"
    names_src = seeds / "stock_names.csv"
    if not names_dest.exists() and names_src.exists():
        shutil.copyfile(names_src, names_dest)

    cache_dest = target / "analytics_cache.json"
    cache_src = seeds / "analytics_cache.json"
    if not cache_dest.exists() and cache_src.exists():
        shutil.copyfile(cache_src, cache_dest)

    return target


def db_path() -> Path:
    return ensure_data_ready() / "sequoia_v2.db"


def names_path() -> Path:
    return data_dir() / "stock_names.csv"


def config_path() -> Path:
    return ensure_data_ready() / "config.json"


def state_db_path() -> Path:
    return ensure_data_ready() / "app_state.db"


def analytics_cache_path() -> Path:
    return ensure_data_ready() / "analytics_cache.json"
