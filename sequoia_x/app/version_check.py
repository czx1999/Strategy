"""应用版本检查：查询 GitHub 最新 Release，判断是否有可用更新。

设计要点：
- 先查 GitHub Releases API（可拿到更新说明），失败再走 releases/latest 跳转地址兜底；
- 结果在进程内缓存：成功缓存 6 小时，失败缓存 10 分钟，避免频繁联网；
- 断网 / 被墙 / 限流时静默降级，不影响应用正常使用。
"""

from __future__ import annotations

import re
import threading
import time
import urllib.parse
from datetime import datetime
from typing import Any

import requests

REPO = "czx1999/Strategy"
RELEASES_URL = f"https://github.com/{REPO}/releases"
LATEST_API = f"https://api.github.com/repos/{REPO}/releases/latest"
LATEST_PAGE = f"{RELEASES_URL}/latest"

SUCCESS_TTL = 6 * 3600
FAIL_TTL = 10 * 60
TIMEOUT = 3.5
USER_AGENT = "Sequoia-X-Desktop"

_lock = threading.Lock()
_state: dict[str, Any] = {"fetched_at": 0.0, "ok": False, "data": None, "error": ""}


def parse_version(text: str) -> tuple[int, int, int] | None:
    """从标签或版本号中提取 (major, minor, patch)。"""
    m = re.search(r"(\d+)\.(\d+)\.(\d+)", str(text or ""))
    if not m:
        return None
    return int(m.group(1)), int(m.group(2)), int(m.group(3))


def _fetch_remote(timeout: float = TIMEOUT) -> dict[str, Any]:
    """联网获取最新 Release 信息，全部失败时抛出 RuntimeError。"""
    errors: list[str] = []

    # 1) GitHub API：包含发布说明与发布时间
    try:
        resp = requests.get(
            LATEST_API,
            headers={"User-Agent": USER_AGENT, "Accept": "application/vnd.github+json"},
            timeout=timeout,
        )
        if resp.status_code == 200:
            payload = resp.json()
            tag = str(payload.get("tag_name") or "").strip()
            ver = parse_version(tag)
            if ver:
                return {
                    "tag": tag,
                    "latest": ".".join(str(x) for x in ver),
                    "url": str(payload.get("html_url") or f"{RELEASES_URL}/tag/{tag}"),
                    "notes": str(payload.get("body") or "").strip()[:6000],
                    "published_at": str(payload.get("published_at") or ""),
                    "source": "api",
                }
        errors.append(f"api: HTTP {resp.status_code}")
    except Exception as exc:  # noqa: BLE001
        errors.append(f"api: {type(exc).__name__}")

    # 2) releases/latest 跳转地址：不占用 API 配额，API 限流时兜底
    try:
        resp = requests.get(
            LATEST_PAGE,
            headers={"User-Agent": USER_AGENT},
            timeout=timeout,
            allow_redirects=True,
        )
        m = re.search(r"/releases/tag/([^/?#]+)", resp.url or "")
        if resp.status_code == 200 and m:
            tag = urllib.parse.unquote(m.group(1)).strip()
            ver = parse_version(tag)
            if ver:
                return {
                    "tag": tag,
                    "latest": ".".join(str(x) for x in ver),
                    "url": f"{RELEASES_URL}/tag/{tag}",
                    "notes": "",
                    "published_at": "",
                    "source": "redirect",
                }
        errors.append(f"redirect: HTTP {resp.status_code}")
    except Exception as exc:  # noqa: BLE001
        errors.append(f"redirect: {type(exc).__name__}")

    raise RuntimeError("; ".join(errors))


def _cached(now: float, force: bool) -> tuple[bool, dict[str, Any] | None, str]:
    """读取进程内缓存，返回 (是否命中, 远端数据, 错误信息)。"""
    with _lock:
        fetched_at = float(_state.get("fetched_at") or 0.0)
        if not force and fetched_at > 0:
            ttl = SUCCESS_TTL if _state.get("ok") else FAIL_TTL
            if now - fetched_at < ttl:
                return True, _state.get("data"), str(_state.get("error") or "")
        try:
            data = _fetch_remote()
            _state.update({"fetched_at": now, "ok": True, "data": data, "error": ""})
            return False, data, ""
        except Exception as exc:  # noqa: BLE001
            _state.update({"fetched_at": now, "ok": False, "data": None, "error": str(exc)})
            return False, None, str(exc)


def reset_cache() -> None:
    """清空进程内缓存（测试用）。"""
    with _lock:
        _state.update({"fetched_at": 0.0, "ok": False, "data": None, "error": ""})


def check_update(current_version: str, force: bool = False) -> dict[str, Any]:
    """检查是否有新版本，返回可直接序列化的字典（不会抛异常）。"""
    now = time.time()
    cached, remote, error = _cached(now, force)
    cur = parse_version(current_version)
    result: dict[str, Any] = {
        "current": current_version,
        "latest": "",
        "tag": "",
        "has_update": False,
        "ahead": False,
        "url": RELEASES_URL,
        "notes": "",
        "published_at": "",
        "source": "",
        "checked_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "cached": cached,
        "error": "",
    }
    if not remote:
        result["error"] = error or "无法获取版本信息"
        return result

    latest = str(remote.get("latest") or "")
    latest_ver = parse_version(latest)
    result.update(
        {
            "latest": latest,
            "tag": str(remote.get("tag") or ""),
            "url": str(remote.get("url") or RELEASES_URL),
            "notes": str(remote.get("notes") or ""),
            "published_at": str(remote.get("published_at") or ""),
            "source": str(remote.get("source") or ""),
        }
    )
    if cur and latest_ver:
        result["has_update"] = latest_ver > cur
        result["ahead"] = latest_ver < cur
    return result
