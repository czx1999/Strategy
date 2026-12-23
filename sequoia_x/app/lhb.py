"""龙虎榜（交易公开信息）：每日上榜个股与买入前五 / 卖出前五营业部席位。

数据来源：东方财富 datacenter 公开接口（无需登录）
- RPT_DAILYBILLBOARD_DETAILSNEW：某日龙虎榜个股、上榜原因与买卖总额
- RPT_BILLBOARD_DAILYDETAILSBUY / SELL：各榜单买入前五、卖出前五营业部

说明：
- 交易所只在收盘后披露（通常 17:00 前后），盘中只能查看上一交易日；
- 交易所披露的是「买入前五 + 卖出前五」共 10 个席位，并非单边前十；
- 席位为营业部名称，不代表真实交易者身份，也不构成投资建议。
数据按日期缓存到 data_dir/lhb/<date>.json。
"""

from __future__ import annotations

import json
import os
import re
import sqlite3
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import date as date_cls
from datetime import datetime, time as dtime, timedelta
from pathlib import Path
from typing import Any

import requests

from sequoia_x.app import paths

_API = "https://datacenter-web.eastmoney.com/api/data/v1/get"
_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/126.0 Safari/537.36"
    ),
    "Referer": "https://data.eastmoney.com/",
}
_PAGE_SIZE = 500
_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_CODE_RE = re.compile(r"^\d{6}$")
_TODAY_TTL = 300   # 当日数据 5 分钟内复用缓存
_EMPTY_TTL = 120   # 未公布日期的空结果 2 分钟内复用缓存
_REPORT_DETAIL = "RPT_DAILYBILLBOARD_DETAILSNEW"
_REPORT_BUY = "RPT_BILLBOARD_DAILYDETAILSBUY"
_REPORT_SELL = "RPT_BILLBOARD_DAILYDETAILSSELL"


# ── 基础工具 ──
def _f(v: Any) -> float:
    try:
        if v is None or v == "":
            return 0.0
        return float(v)
    except (TypeError, ValueError):
        return 0.0


def _api(report: str, filter_expr: str, page_size: int = _PAGE_SIZE) -> list[dict[str, Any]]:
    """分页读取东方财富 datacenter 报表；无数据返回空列表，网络等异常抛出。"""
    rows: list[dict[str, Any]] = []
    page = 1
    while page <= 8:
        params = {
            "reportName": report,
            "columns": "ALL",
            "filter": filter_expr,
            "pageNumber": str(page),
            "pageSize": str(page_size),
            "source": "WEB",
            "client": "WEB",
        }
        data: list[dict[str, Any]] = []
        res: dict[str, Any] = {}
        last_err: Exception | None = None
        for attempt in range(2):
            try:
                resp = requests.get(_API, params=params, headers=_HEADERS, timeout=15)
                resp.raise_for_status()
                payload = resp.json()
                res = payload.get("result") or {}
                data = res.get("data") or []
                msg = payload.get("message")
                if not payload.get("success") and not data and msg not in (None, "", "ok", "返回数据为空"):
                    raise RuntimeError(f"接口返回错误：{msg}")
                last_err = None
                break
            except Exception as exc:  # noqa: BLE001
                last_err = exc
                time.sleep(0.5 * (attempt + 1))
        if last_err is not None:
            raise RuntimeError(f"龙虎榜接口请求失败：{type(last_err).__name__}: {last_err}")
        if not data:
            break
        rows.extend(data)
        try:
            pages = int(res.get("pages") or 1)
        except (TypeError, ValueError):
            pages = 1
        if page >= pages:
            break
        page += 1
    return rows


def short_seat(name: str) -> str:
    """营业部简称：去掉“股份有限公司 / 证券营业部”等字样，便于表格展示。"""
    s = (name or "").strip()
    if not s:
        return ""
    if s.endswith("专用"):
        return s
    for token in ("股份有限公司", "有限责任公司", "有限公司"):
        s = s.replace(token, "")
    if s.endswith("证券营业部"):
        s = s[: -len("证券营业部")]
    elif s.endswith("营业部"):
        s = s[: -len("营业部")]
    return s or name


def board_label(explanation: str) -> str:
    """把上榜原因压缩成短标签。"""
    e = explanation or ""
    if "连续三个交易日" in e:
        if "涨幅" in e or "上涨" in e:
            return "3日涨幅偏离20%"
        if "跌幅" in e or "下跌" in e:
            return "3日跌幅偏离20%"
    if "涨幅偏离值达到7%" in e:
        return "日涨幅偏离7%"
    if "跌幅偏离值达到7%" in e:
        return "日跌幅偏离7%"
    if "振幅值达到15%" in e:
        return "日振幅15%"
    if "换手率达到20%" in e:
        return "日换手20%"
    if "无价格涨跌幅限制" in e:
        return "无涨跌幅限制"
    return e[:16] if e else "龙虎榜"


def _xueqiu_url(code: str, secucode: str = "") -> str:
    suffix = secucode.split(".")[-1].upper() if "." in (secucode or "") else ""
    if suffix not in ("SH", "SZ", "BJ"):
        if code.startswith(("6",)):
            suffix = "SH"
        elif code.startswith(("4", "8", "9")):
            suffix = "BJ"
        else:
            suffix = "SZ"
    return f"https://xueqiu.com/S/{suffix}{code}"


# ── 数据组装（纯函数，便于单测） ──
def _seat_map(rows: list[dict[str, Any]]) -> dict[tuple[str, str], list[dict[str, Any]]]:
    out: dict[tuple[str, str], list[dict[str, Any]]] = {}
    for r in rows:
        code = str(r.get("SECURITY_CODE") or "").strip().zfill(6)
        expl = str(r.get("EXPLANATION") or "")
        full = str(r.get("OPERATEDEPT_NAME") or "").strip()
        if not code or not full:
            continue
        out.setdefault((code, expl), []).append(
            {
                "name": short_seat(full),
                "full": full,
                "buy": _f(r.get("BUY")),
                "sell": _f(r.get("SELL")),
                "net": _f(r.get("NET")),
            }
        )
    return out


def _top_seats(items: list[dict[str, Any]], field: str, n: int = 5) -> list[dict[str, Any]]:
    """取前 n 个席位。注意“机构专用 / 深股通专用”同一榜单可能出现多行（多个席位合并显示同名），
    因此只去掉完全相同的行，不按营业部名称去重。"""
    seen: set[tuple[str, float, float]] = set()
    uniq: list[dict[str, Any]] = []
    for it in items:
        key = (it["full"], round(it["buy"], 2), round(it["sell"], 2))
        if key in seen:
            continue
        seen.add(key)
        uniq.append(it)
    return sorted(uniq, key=lambda x: x[field], reverse=True)[:n]


def _build_summary(stocks: list[dict[str, Any]]) -> dict[str, Any]:
    net_buy = [s for s in stocks if s["net_amt"] > 0]
    net_sell = [s for s in stocks if s["net_amt"] < 0]
    top_buy = max(stocks, key=lambda s: s["net_amt"], default=None)
    top_sell = min(stocks, key=lambda s: s["net_amt"], default=None)

    def brief(s: dict[str, Any] | None) -> dict[str, Any] | None:
        if not s:
            return None
        return {"code": s["code"], "name": s["name"], "net_amt": s["net_amt"]}

    return {
        "total_stocks": len(stocks),
        "net_buy_count": len(net_buy),
        "net_sell_count": len(net_sell),
        "top_buy": brief(top_buy if top_buy and top_buy["net_amt"] > 0 else None),
        "top_sell": brief(top_sell if top_sell and top_sell["net_amt"] < 0 else None),
    }


def assemble_day(
    date: str,
    details: list[dict[str, Any]],
    buy_rows: list[dict[str, Any]],
    sell_rows: list[dict[str, Any]],
) -> dict[str, Any]:
    """把明细 + 买卖席位原始行组装成按个股聚合的结构。"""
    buy_map = _seat_map(buy_rows)
    sell_map = _seat_map(sell_rows)
    stocks: dict[str, dict[str, Any]] = {}
    for d in details:
        code = str(d.get("SECURITY_CODE") or "").strip().zfill(6)
        if not code or code == "":
            continue
        expl = str(d.get("EXPLANATION") or "")
        board = {
            "name": expl,
            "label": board_label(expl),
            "explain": str(d.get("EXPLAIN") or ""),
            "net_amt": _f(d.get("BILLBOARD_NET_AMT")),
            "buy_amt": _f(d.get("BILLBOARD_BUY_AMT")),
            "sell_amt": _f(d.get("BILLBOARD_SELL_AMT")),
            "buy": _top_seats(buy_map.get((code, expl), []), "buy"),
            "sell": _top_seats(sell_map.get((code, expl), []), "sell"),
        }
        entry = stocks.get(code)
        if entry is None:
            entry = {
                "code": code,
                "name": str(d.get("SECURITY_NAME_ABBR") or ""),
                "close": _f(d.get("CLOSE_PRICE")),
                "change_rate": _f(d.get("CHANGE_RATE")),
                "turnover_rate": _f(d.get("TURNOVERRATE")),
                "xueqiu": _xueqiu_url(code, str(d.get("SECUCODE") or "")),
                "boards": [],
            }
            stocks[code] = entry
        if not any(b["name"] == expl for b in entry["boards"]):
            entry["boards"].append(board)

    result: list[dict[str, Any]] = []
    for entry in stocks.values():
        entry["boards"].sort(key=lambda b: b["buy_amt"] + b["sell_amt"], reverse=True)
        primary = entry["boards"][0]
        entry["net_amt"] = primary["net_amt"]
        entry["buy_amt"] = primary["buy_amt"]
        entry["sell_amt"] = primary["sell_amt"]
        entry["board_count"] = len(entry["boards"])
        result.append(entry)
    result.sort(key=lambda s: s["net_amt"], reverse=True)
    return {"stocks": result, "summary": _build_summary(result)}


# ── 缓存 ──
def _cache_file(date: str) -> Path:
    d = paths.data_dir() / "lhb"
    d.mkdir(parents=True, exist_ok=True)
    return d / f"{date}.json"


def _read_cache(date: str) -> dict[str, Any] | None:
    p = _cache_file(date)
    if not p.exists():
        return None
    try:
        with open(p, "r", encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) and data.get("date") == date else None
    except Exception:  # noqa: BLE001
        return None


def _write_cache(date: str, payload: dict[str, Any]) -> None:
    p = _cache_file(date)
    tmp = p.with_suffix(".part")
    try:
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False)
        tmp.replace(p)
    except Exception:  # noqa: BLE001
        try:
            tmp.unlink(missing_ok=True)
        except Exception:  # noqa: BLE001
            pass


def _local_names() -> dict[str, str]:
    names: dict[str, str] = {}
    try:
        import csv

        p = paths.names_path()
        if p.exists():
            with open(p, "r", encoding="utf-8") as f:
                for row in csv.DictReader(f):
                    code = str(row.get("code") or "").strip()
                    if code:
                        names[code] = (row.get("name") or "").strip()
    except Exception:  # noqa: BLE001
        pass
    return names


def _fill_missing_names(stocks: list[dict[str, Any]]) -> None:
    if all(s.get("name") for s in stocks):
        return
    names = _local_names()
    for s in stocks:
        if not s.get("name"):
            s["name"] = names.get(s["code"], "")


# ── 交易日 / 默认日期 ──
def _prev_weekday(d: date_cls) -> date_cls:
    d = d - timedelta(days=1)
    while d.weekday() >= 5:
        d -= timedelta(days=1)
    return d


def _recent_db_dates(limit: int = 10) -> list[str]:
    db = paths.db_path()
    if not db.exists():
        return []
    try:
        with sqlite3.connect(f"file:{db}?mode=ro", uri=True) as conn:
            rows = conn.execute(
                "SELECT DISTINCT date FROM stock_daily ORDER BY date DESC LIMIT ?", (limit,)
            ).fetchall()
        return [str(r[0]) for r in rows if r and r[0]]
    except Exception:  # noqa: BLE001
        return []


_SUGGEST_CACHE: dict[str, Any] = {}


def suggest_dates(now: datetime | None = None, limit: int = 6) -> list[str]:
    """最近可选日期。stock_daily 没有单独的 date 索引，DISTINCT date 全表扫描约 0.5s，
    因此按数据库文件与当天日期做进程内缓存，避免每次打开龙虎榜页都扫一遍。"""
    now = now or datetime.now()
    today = now.date()
    db = paths.db_path()
    try:
        st = os.stat(db) if db.exists() else None
        key = ((st.st_mtime_ns, st.st_size) if st else None, today.isoformat(), limit)
    except Exception:  # noqa: BLE001
        key = None
    if key is not None:
        cached = _SUGGEST_CACHE.get("key")
        if cached == key:
            return list(_SUGGEST_CACHE.get("data") or [])
    dates = set(_recent_db_dates(limit + 2))
    if today.weekday() < 5:
        dates.add(today.isoformat())
    elif today.weekday() == 5:
        dates.add((today - timedelta(days=1)).isoformat())
    out = sorted(dates, reverse=True)[:limit]
    if key is not None:
        _SUGGEST_CACHE["key"] = key
        _SUGGEST_CACHE["data"] = list(out)
    return out


def _day_has_data(date: str) -> bool:
    cached = _read_cache(date)
    if cached is not None:
        if cached.get("published"):
            return True
        if time.time() - float(cached.get("fetched_at") or 0) < _EMPTY_TTL:
            return False
    try:
        rows = _api(_REPORT_DETAIL, f"(TRADE_DATE='{date}')", page_size=1)
    except Exception:  # noqa: BLE001
        return False
    return bool(rows)


def latest_published_date(now: datetime | None = None) -> str:
    """最新已公布龙虎榜的交易日：工作日 17:00 后尝试当天，否则从上一工作日往前找。"""
    now = now or datetime.now()
    today = now.date()
    if today.weekday() < 5 and now.time() >= dtime(17, 0):
        d = today
    else:
        d = _prev_weekday(today)
    for _ in range(10):
        if _day_has_data(d.isoformat()):
            return d.isoformat()
        d = _prev_weekday(d)
    return d.isoformat()


def _prev_available(date: str) -> str | None:
    d = date_cls.fromisoformat(date)
    for _ in range(10):
        d = _prev_weekday(d)
        if _day_has_data(d.isoformat()):
            return d.isoformat()
    return None


def _fetch_day_remote(date: str) -> dict[str, Any]:
    details = _api(_REPORT_DETAIL, f"(TRADE_DATE='{date}')")
    if not details:
        return {"date": date, "published": False, "stocks": [], "summary": _build_summary([])}
    buy_rows = _api(_REPORT_BUY, f"(TRADE_DATE='{date}')")
    sell_rows = _api(_REPORT_SELL, f"(TRADE_DATE='{date}')")
    built = assemble_day(date, details, buy_rows, sell_rows)
    stocks = built["stocks"]
    _fill_missing_names(stocks)
    return {
        "date": date,
        "published": True,
        "source": "eastmoney",
        "stocks": stocks,
        "summary": built["summary"],
    }


def _with_meta(
    payload: dict[str, Any],
    requested: str | None,
    today: str,
    now: datetime,
) -> dict[str, Any]:
    date = str(payload.get("date") or "")
    published = bool(payload.get("published"))
    out: dict[str, Any] = {
        "date": date,
        "today": today,
        "requested_date": requested or date,
        "auto": requested is None,
        "published": published,
        "stocks": payload.get("stocks") or [],
        "summary": payload.get("summary") or _build_summary([]),
        "downloaded_at": payload.get("fetched_at_text") or "",
        "source": payload.get("source") or "eastmoney",
        "suggest_dates": suggest_dates(now),
        "notice": "",
        "prev_available": None,
        "offline": False,
    }
    if not published:
        prev = _prev_available(date) if date else None
        out["prev_available"] = prev
        if date == today:
            if now.time() < dtime(17, 0):
                out["notice"] = (
                    "今日龙虎榜尚未公布（交易所通常在每个交易日 17:00 前后披露），目前只能查看上一交易日。"
                )
            else:
                out["notice"] = "今日龙虎榜可能正在发布中（通常 17:00 后陆续更新），可稍后点击「刷新」重试。"
        else:
            out["notice"] = f"{date} 没有龙虎榜数据（可能当日休市，或数据尚未更新）。"
    return out


def get_day(date: str | None = None, refresh: bool = False, now: datetime | None = None) -> dict[str, Any]:
    """读取某日龙虎榜（默认最新已公布交易日），带本地缓存。"""
    now = now or datetime.now()
    today = now.date().isoformat()
    requested = (date or "").strip() or None
    if requested is not None and not _DATE_RE.match(requested):
        raise ValueError("日期格式应为 YYYY-MM-DD")
    try:
        if requested is not None:
            target = date_cls.fromisoformat(requested).isoformat()
        else:
            target = latest_published_date(now)
    except ValueError as exc:
        raise ValueError(f"无效日期：{requested}") from exc

    cached = _read_cache(target)
    if cached is not None and not refresh:
        age = time.time() - float(cached.get("fetched_at") or 0)
        published = bool(cached.get("published"))
        if published and (target < today or age < _TODAY_TTL):
            return _with_meta(cached, requested, today, now)
        if not published and age < _EMPTY_TTL and target < today:
            return _with_meta(cached, requested, today, now)
        if not published and target == today and age < _EMPTY_TTL:
            return _with_meta(cached, requested, today, now)

    offline = False
    err_msg = ""
    try:
        payload = _fetch_day_remote(target)
        payload["fetched_at"] = time.time()
        payload["fetched_at_text"] = now.strftime("%Y-%m-%d %H:%M:%S")
        _write_cache(target, payload)
    except Exception as exc:  # noqa: BLE001
        if cached is None:
            raise
        payload = dict(cached)
        offline = True
        err_msg = f"{type(exc).__name__}: {exc}"
    out = _with_meta(payload, requested, today, now)
    if offline:
        out["offline"] = True
        out["offline_reason"] = err_msg
    return out


def lookup_stock(
    code: str,
    days: int = 60,
    limit_dates: int = 6,
    now: datetime | None = None,
) -> dict[str, Any]:
    """按个股查询近 N 天龙虎榜上榜记录（含每次的买卖席位）。"""
    raw = (code or "").strip().lower()
    raw = re.sub(r"^(sh|sz|bj)", "", raw)
    if not _CODE_RE.match(raw):
        raise ValueError("股票代码应为 6 位数字")
    code = raw
    now = now or datetime.now()
    since = (now.date() - timedelta(days=days)).isoformat()
    details = _api(
        _REPORT_DETAIL,
        f'(SECURITY_CODE="{code}")(TRADE_DATE>=\'{since}\')',
        page_size=200,
    )
    if not details:
        return {"code": code, "name": _local_names().get(code, ""), "days": days, "records": []}
    name = str(details[0].get("SECURITY_NAME_ABBR") or "") or _local_names().get(code, "")
    dates = sorted(
        {str(d.get("TRADE_DATE") or "")[:10] for d in details if d.get("TRADE_DATE")},
        reverse=True,
    )
    dates = [d for d in dates if _DATE_RE.match(d)][:limit_dates]

    def load(d: str) -> dict[str, Any] | None:
        try:
            day = get_day(d, now=now)
        except Exception:  # noqa: BLE001
            return None
        for s in day.get("stocks") or []:
            if s.get("code") == code:
                return {
                    "date": d,
                    "close": s.get("close"),
                    "change_rate": s.get("change_rate"),
                    "turnover_rate": s.get("turnover_rate"),
                    "net_amt": s.get("net_amt"),
                    "boards": s.get("boards") or [],
                }
        return None

    records: list[dict[str, Any]] = []
    if dates:
        with ThreadPoolExecutor(max_workers=min(4, len(dates))) as pool:
            for rec in pool.map(load, dates):
                if rec:
                    records.append(rec)
    records.sort(key=lambda r: r["date"], reverse=True)
    return {"code": code, "name": name, "days": days, "records": records}
