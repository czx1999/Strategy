"""个股走势详情：实时分时/报价（腾讯行情）+ 本地后复权日 K + 统一 B/S 点。

只读数据，不写行情库、不推送。分时逐分钟回算出的 B/S 事件用于在分时走势线上标注触发点。
"""

from __future__ import annotations

import re
import sqlite3
import time
from datetime import datetime
from typing import Any

import requests

from sequoia_x.app import bs_points, intraday, paths

_TX_MINUTE_URLS = (
    "https://web.ifzq.gtimg.cn/appstock/app/minute/query?code={code}",
    "https://proxy.finance.qq.com/ifzqgtimg/appstock/app/minute/query?code={code}",
)
_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/120.0 Safari/537.36",
    "Referer": "https://gu.qq.com/",
}
_DAILY_BARS = 120
_CACHE_TTL = 1.2  # 秒；分时详情同一股票短时间重复打开时复用（配合个股走势 3 秒自动刷新）
_CACHE: dict[str, tuple[float, dict[str, Any]]] = {}


class StockLookupError(ValueError):
    """股票搜索无结果 / 名称模糊时抛出，携带候选项。"""

    def __init__(self, message: str, suggestions: list[dict[str, str]] | None = None) -> None:
        super().__init__(message)
        self.suggestions = suggestions or []


def market_code(symbol: str) -> str:
    if symbol.startswith("6"):
        return "sh" + symbol
    if symbol.startswith(("4", "8", "9")):
        return "bj" + symbol
    return "sz" + symbol


def _to_float(v: Any, default: float = 0.0) -> float:
    try:
        x = float(v)
        return x if x == x else default  # NaN -> default
    except (TypeError, ValueError):
        return default


def _minute_index(hhmm: str) -> int:
    """把 HHMM 映射到分时横轴：09:30=0，11:30=120，13:00=120，15:00=240。"""
    hh = int(hhmm[:2])
    mm = int(hhmm[2:])
    minutes = hh * 60 + mm
    if minutes <= 11 * 60 + 30:
        return max(0, minutes - (9 * 60 + 30))
    if minutes <= 13 * 60:
        return 120
    return min(240, 120 + (minutes - 13 * 60))


def _stock_names() -> dict[str, str]:
    try:
        from sequoia_x.app import runner

        return runner.load_names()
    except Exception:  # noqa: BLE001
        return {}


def resolve_symbol(query: str) -> tuple[str | None, list[dict[str, str]]]:
    """解析代码或名称；唯一命中返回 (symbol, [])，模糊/无命中返回 (None, 候选)。"""
    raw = str(query or "").strip()
    if not raw:
        raise StockLookupError("请输入股票代码或名称")
    m = re.fullmatch(r"(?i)(sh|sz|bj)?(\d{6})", raw)
    if m:
        return m.group(2), []
    names = _stock_names()
    q = raw.lower()
    exact = sorted((s, n) for s, n in names.items() if n.lower() == q)
    if len(exact) == 1:
        return exact[0][0], []
    partial = sorted((s, n) for s, n in names.items() if q in n.lower())
    if len(partial) == 1:
        return partial[0][0], []
    if partial:
        return None, [{"symbol": s, "name": n} for s, n in partial[:8]]
    raise StockLookupError(f"未找到股票「{raw}」，请输入 6 位代码或名称中的关键字")


def _infer_vol_unit(raw_rows: list[Any]) -> float:
    """按「成交额 / 累计成交量 ≈ 价格」判断分时成交量单位：手(×100) 还是股(×1)。

    腾讯接口不同板块单位不一致（例如 688 科创板累计量为股，主板为手），
    不判断会让均价、成交量与 B/S 量能计算错位。
    """
    votes = {1.0: 0, 100.0: 0}
    for row in raw_rows[:12]:
        parts = str(row).split()
        if len(parts) < 4:
            continue
        try:
            p = float(parts[1])
            cum = float(parts[2])
            amt = float(parts[3])
        except ValueError:
            continue
        if p <= 0 or cum <= 0 or amt <= 0:
            continue
        per = amt / cum
        votes[1.0 if abs(per - p) <= abs(per - p * 100.0) else 100.0] += 1
    return 1.0 if votes[1.0] > votes[100.0] else 100.0


def _fetch_minute(symbol: str) -> dict[str, Any]:
    code = market_code(symbol)
    last_err: Exception | None = None
    payload: Any = None
    for url in _TX_MINUTE_URLS:
        for attempt in range(2):
            try:
                r = requests.get(url.format(code=code), headers=_HEADERS, timeout=7)
                r.raise_for_status()
                payload = r.json()
                break
            except Exception as exc:  # noqa: BLE001
                last_err = exc
                time.sleep(0.25)
        else:
            continue
        break
    if payload is None:
        raise RuntimeError(f"实时行情获取失败：{type(last_err).__name__}: {last_err}")

    node = (payload.get("data") or {}).get(code) if isinstance(payload, dict) else None
    if not isinstance(node, dict):
        raise RuntimeError(f"未找到股票 {symbol} 的实时行情（代码可能不存在）")
    data_node = node.get("data") or {}
    raw_rows = data_node.get("data") or []
    if not raw_rows:
        raise RuntimeError(f"{symbol} 暂无分时数据（可能停牌、尚未开盘或代码不存在）")
    date_raw = str(data_node.get("date") or "").strip()
    date = f"{date_raw[:4]}-{date_raw[4:6]}-{date_raw[6:8]}" if len(date_raw) == 8 else datetime.now().strftime("%Y-%m-%d")

    qt_box = node.get("qt") or {}
    qt = qt_box.get(code) if isinstance(qt_box, dict) else None
    if not isinstance(qt, list) or len(qt) < 36:
        raise RuntimeError(f"{symbol} 实时报价字段不完整，请稍后重试")

    name = str(qt[1] or "").strip()
    price = _to_float(qt[3])
    prev_close = _to_float(qt[4])
    open_price = _to_float(qt[5])
    high = _to_float(qt[33])
    low = _to_float(qt[34])
    time_raw = str(qt[30] or "")
    time_str = (
        f"{time_raw[8:10]}:{time_raw[10:12]}:{time_raw[12:14]}"
        if len(time_raw) >= 14
        else ""
    )

    unit = _infer_vol_unit(raw_rows)
    minutes: list[dict[str, Any]] = []
    prev_cum = 0.0
    last_price = price
    for row in raw_rows:
        parts = str(row).split()
        if len(parts) < 3:
            continue
        hhmm = parts[0]
        if not re.fullmatch(r"\d{4}", hhmm):
            continue
        if hhmm > "1500":
            continue
        p = _to_float(parts[1])
        cum_lots = _to_float(parts[2])
        cum_amt = _to_float(parts[3]) if len(parts) > 3 else 0.0
        if p <= 0:
            continue
        vol_shares = max(0.0, (cum_lots - prev_cum) * unit)
        prev_cum = max(prev_cum, cum_lots)
        avg = (cum_amt / (cum_lots * unit)) if cum_lots > 0 and cum_amt > 0 else p
        minutes.append(
            {
                "time": f"{hhmm[:2]}:{hhmm[2:]}",
                "index": _minute_index(hhmm),
                "price": round(p, 3),
                "avg": round(avg, 3),
                "vol": round(vol_shares, 0),
                "cum_vol": round(cum_lots * unit, 0),
            }
        )
        last_price = p
    if not minutes:
        raise RuntimeError(f"{symbol} 分时数据解析为空，请稍后重试")

    if price <= 0:
        price = last_price
    if open_price <= 0:
        open_price = minutes[0]["price"]
    if high <= 0:
        high = max(m["price"] for m in minutes)
    if low <= 0:
        low = min(m["price"] for m in minutes)
    high = max(high, price, open_price)
    low = min(low, price, open_price)
    if prev_close <= 0:
        raise RuntimeError(f"{symbol} 昨收价缺失，无法计算涨跌幅与 B/S 点")
    change = price - prev_close
    change_rate = change / prev_close * 100.0
    total_vol = prev_cum * unit
    total_amt = _to_float(qt[35].split("/")[2]) if isinstance(qt[35], str) and qt[35].count("/") >= 2 else 0.0
    if total_amt <= 0:
        total_amt = total_vol * (sum(m["price"] for m in minutes) / len(minutes))

    return {
        "symbol": symbol,
        "name": name,
        "date": date,
        "price": round(price, 3),
        "prev_close": round(prev_close, 3),
        "open": round(open_price, 3),
        "high": round(high, 3),
        "low": round(low, 3),
        "change": round(change, 3),
        "change_rate": round(change_rate, 2),
        "volume": round(total_vol, 0),
        "amount": round(total_amt, 2),
        "time": time_str or minutes[-1]["time"],
        "minutes": minutes,
    }


def _load_daily(symbol: str, db_path: str, before_or_on: str) -> list[dict[str, Any]]:
    conn = sqlite3.connect(db_path)
    try:
        rows = conn.execute(
            "SELECT date, open, high, low, close, volume, turnover FROM stock_daily "
            "WHERE symbol = ? AND date <= ? ORDER BY date DESC LIMIT ?",
            (symbol, before_or_on, _DAILY_BARS),
        ).fetchall()
    finally:
        conn.close()
    out = [
        {
            "date": str(r[0]),
            "open": _to_float(r[1]),
            "high": _to_float(r[2]),
            "low": _to_float(r[3]),
            "close": _to_float(r[4]),
            "volume": _to_float(r[5]),
            "turnover": _to_float(r[6]),
        }
        for r in reversed(rows)
    ]
    return out


def get_stock_detail(query: str, db_path: str | None = None) -> dict[str, Any]:
    """查询个股实时分时、报价、日 K 与统一 B/S 点。"""
    symbol, suggestions = resolve_symbol(query)
    if symbol is None:
        names = _stock_names()
        hint = "、".join(f"{x['symbol']} {x['name']}" for x in suggestions[:5])
        raise StockLookupError(f"找到多只匹配股票，请输入 6 位代码：{hint}", suggestions)

    now = time.time()
    hit = _CACHE.get(symbol)
    if hit and now - hit[0] < _CACHE_TTL:
        return hit[1]

    db = str(db_path or paths.db_path())
    info = _fetch_minute(symbol)
    minute_date = info["date"]
    prev_close_raw = info["prev_close"]

    daily_bars = _load_daily(symbol, db, minute_date)
    hist_before = [b for b in daily_bars if b["date"] < minute_date]
    has_today_db = any(b["date"] == minute_date for b in daily_bars)

    ratio = 1.0
    if hist_before and prev_close_raw > 0:
        raw = hist_before[-1]["close"] / prev_close_raw
        if 0.02 <= raw <= 20.0:
            ratio = raw

    minutes = info["minutes"]
    events: list[dict[str, Any]] = []
    if len(hist_before) >= bs_points._MIN_BARS and minutes:
        events = bs_points.compute_intraday_events(
            [b["close"] for b in hist_before],
            [b["volume"] for b in hist_before],
            minutes,
            ratio=ratio,
        )

    # 今日尚未入库时，用实时报价按与盘中预选相同口径拼出今日临时日 K（仅用于图表展示）
    chart_bars = list(daily_bars)
    if not has_today_db:
        chart_bars.append(
            {
                "date": minute_date,
                "open": info["open"] * ratio,
                "high": info["high"] * ratio,
                "low": info["low"] * ratio,
                "close": info["price"] * ratio,
                "volume": info["volume"],
                "turnover": info["amount"] * ratio,
                "temp": True,
            }
        )

    closes = [b["close"] for b in chart_bars]
    volumes = [b["volume"] for b in chart_bars]
    series = bs_points.evaluate_series(closes, volumes) if len(closes) >= bs_points._MIN_BARS else None

    daily_out: list[dict[str, Any]] = []
    for i, b in enumerate(chart_bars):
        item: dict[str, Any] = {
            "date": b["date"],
            "open": round(b["open"], 3),
            "high": round(b["high"], 3),
            "low": round(b["low"], 3),
            "close": round(b["close"], 3),
            "volume": round(b["volume"], 0),
        }
        if b.get("temp"):
            item["temp"] = True
        if series is not None:
            for k in ("mid", "top", "bottom"):
                val = float(series[k][i]) if i < len(series[k]) else float("nan")
                item[k] = round(val, 3) if val == val and abs(val) < 1e9 else None
            sig = bs_points.signal_at(series, i)
            item["b"] = sig["b"]
            item["s"] = sig["s"]
            if sig["b"]:
                item["b_reason"] = sig["b_reason"]
            if sig["s"]:
                item["s_reason"] = sig["s_reason"]
        daily_out.append(item)

    result: dict[str, Any] = {
        "symbol": symbol,
        "name": info["name"],
        "date": minute_date,
        "quote": {
            "price": info["price"],
            "prev_close": info["prev_close"],
            "open": info["open"],
            "high": info["high"],
            "low": info["low"],
            "change": info["change"],
            "change_rate": info["change_rate"],
            "volume": info["volume"],
            "amount": info["amount"],
            "time": info["time"],
        },
        "minutes": minutes,
        "events": events,
        "daily": daily_out,
        "bs_legend": bs_points.LEGEND,
        "session": intraday.session_status(),
        "updated_at": datetime.now().strftime("%H:%M:%S"),
        "notice": "分时与报价来自腾讯行情；日 K 为本地后复权数据，今日临时 K 线按盘中预选相同口径缩放。B/S 点由四套通达信公式统一合并计算，触发后保留在对应价位，仅作信号提示，不构成买卖建议。",
    }
    _CACHE[symbol] = (now, result)
    if len(_CACHE) > 32:
        for k in sorted(_CACHE, key=lambda x: _CACHE[x][0])[:-16]:
            _CACHE.pop(k, None)
    return result
