"""东方财富主力资金流（全市场今日 / 5日 / 10日主力净流入，单位：亿元）。

口径：主力净流入 = 超大单 + 大单净额（东方财富资金流向）。
散户/中单不计入；盘中为实时值，收盘后为当日收盘值。
带内存缓存（默认 90 秒），供选股 / 盘中预选 / 试跑共用。
"""

from __future__ import annotations

import threading
import time
from concurrent.futures import ThreadPoolExecutor
from typing import Any

import requests

_URL = "https://push2.eastmoney.com/api/qt/clist/get"
_FS = "m:0+t:6+f:!2,m:0+t:80+f:!2,m:1+t:2+f:!2,m:1+t:23+f:!2,m:0+t:81+s:2048"
_FIELDS = "f12,f14,f62,f164,f174"
_UT = "b2884a393a59ad64002292a3e90d46a5"
_PAGE_SIZE = 100
_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/120.0 Safari/537.36",
    "Referer": "https://data.eastmoney.com/",
}
_TTL = 90.0
_WORKERS = 6
_RETRIES = 4
_LOCK = threading.Lock()
_CACHE: dict[str, Any] = {"ts": 0.0, "data": {}}


def _page(pn: int) -> tuple[int, list[dict[str, Any]], int]:
    params = {
        "pn": pn,
        "pz": _PAGE_SIZE,
        "po": 1,
        "np": 1,
        "ut": _UT,
        "fltt": 2,
        "invt": 2,
        "fid": "f62",
        "fs": _FS,
        "fields": _FIELDS,
    }
    last_err: Exception | None = None
    for attempt in range(_RETRIES):
        try:
            r = requests.get(_URL, params=params, headers=_HEADERS, timeout=10)
            r.raise_for_status()
            data = (r.json() or {}).get("data") or {}
            diff = data.get("diff") or []
            if isinstance(diff, dict):
                diff = list(diff.values())
            total = int(data.get("total") or 0)
            return pn, list(diff), total
        except Exception as exc:  # noqa: BLE001
            last_err = exc
            time.sleep(0.35 + 0.35 * attempt)
    raise RuntimeError(f"主力资金数据获取失败：网络或接口异常（第 {pn} 页）") from last_err


def _to_yi(v: Any) -> float | None:
    if v is None or v == "-" or v == "":
        return None
    try:
        return round(float(v) / 1e8, 4)
    except (TypeError, ValueError):
        return None


def fetch_main_net_flow(force: bool = False) -> dict[str, dict[str, float | None]]:
    """返回 {symbol: {"today": 亿, "d5": 亿, "d10": 亿}}；失败时抛出 RuntimeError。"""
    now = time.time()
    with _LOCK:
        if not force and _CACHE["data"] and now - _CACHE["ts"] < _TTL:
            return dict(_CACHE["data"])

    pn, first, total_raw = _page(1)
    if not first or total_raw <= 0:
        raise RuntimeError("主力资金数据获取失败：接口返回为空，可能行情源暂不可用")
    pages = (total_raw + _PAGE_SIZE - 1) // _PAGE_SIZE
    rows: list[dict[str, Any]] = list(first)
    if pages > 1:
        with ThreadPoolExecutor(max_workers=_WORKERS) as ex:
            futures = [ex.submit(_page, n) for n in range(2, pages + 1)]
            for fut in futures:
                _, diff, _ = fut.result()
                rows.extend(diff)

    out: dict[str, dict[str, float | None]] = {}
    for rec in rows:
        code = str(rec.get("f12") or "").strip()
        if len(code) != 6 or not code.isdigit():
            continue
        out[code] = {
            "name": str(rec.get("f14") or "").strip(),
            "today": _to_yi(rec.get("f62")),
            "d5": _to_yi(rec.get("f164")),
            "d10": _to_yi(rec.get("f174")),
        }
    if len(out) < int(total_raw * 0.85):
        raise RuntimeError(f"主力资金数据不完整（{len(out)}/{total_raw}）")
    with _LOCK:
        _CACHE["ts"] = time.time()
        _CACHE["data"] = out
    return dict(out)


def main_net_inflow_5d(symbol: str, force: bool = False) -> float | None:
    data = fetch_main_net_flow(force=force)
    item = data.get(str(symbol))
    return None if not item else item.get("d5")


def clear_cache() -> None:
    with _LOCK:
        _CACHE["ts"] = 0.0
        _CACHE["data"] = {}
