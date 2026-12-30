"""盘中 B/S 实时监控：轮询「盘中预选」股票池，记录最近 1 分钟内新触发的统一 B/S 点。

做法：
    - 每次刷新用腾讯批量报价取股票池最新价与今日累计成交量，按与盘中预选相同的复权
      口径拼出「今日临时日 K」，复用 bs_points 的统一规则计算当前 B/S 状态；
    - 与上一次刷新（或刚生成的盘中预选 B/S 状态）对比，只在「未触发 → 触发」的瞬间
      记录事件（B / S），同一股票同方向 60 秒内重复触发合并为一条并累加 hits；
    - 返回最近 60 秒内的事件（前端分买点 B / 卖点 S 两个区域展示）和今日全部记录。

只读行情与数据库，不写库、不推飞书；状态与当日记录保存在本进程内存中，重启清空。
"""

from __future__ import annotations

import re
import sqlite3
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from typing import Any

import numpy as np
import requests

from sequoia_x.app import bs_points, intraday, paths, stock_detail

_RECENT_SEC = 60.0
_BASELINE_GAP_SEC = 180.0
_EVENT_COOLDOWN_SEC = 60.0
_MAX_EVENTS = 300

_QT_URL = "https://qt.gtimg.cn/q="
_QT_HEADERS = {"User-Agent": "Mozilla/5.0", "Referer": "https://gu.qq.com/"}
_QT_CHUNK = 60
_QT_WORKERS = 6

_REFRESH_LOCK = threading.Lock()
_LOCK = threading.Lock()

_HIST: dict[str, Any] = {"day": "", "data": {}}
_EVAL_CACHE: dict[str, tuple[float, float, dict[str, Any]]] = {}


def _new_state() -> dict[str, Any]:
    return {
        "day": "",
        "states": {},
        "events": [],
        "seq": 0,
        "poll_count": 0,
        "last_poll_ts": 0.0,
        "last_poll_at": "",
        "last_duration_sec": 0.0,
        "last_error": "",
        "pool_meta": None,
        "evaluated": 0,
        "missing": 0,
        "baseline": "",
        "last_message": "",
        "last_new_ids": [],
    }


_STATE: dict[str, Any] = _new_state()


def reset_state() -> None:
    """清空监控状态（测试与手动重置用）。"""
    global _STATE
    with _LOCK:
        _STATE = _new_state()
    _HIST["day"] = ""
    _HIST["data"] = {}
    _EVAL_CACHE.clear()


def _now_ts() -> float:
    return time.time()


def _fmt_ts(ts: float, fmt: str) -> str:
    return datetime.fromtimestamp(ts).strftime(fmt)


def _to_num(v: Any) -> float:
    try:
        return float(v)
    except (TypeError, ValueError):
        return 0.0


# ── 腾讯批量报价 ──

def _parse_qt_text(text: str, out: dict[str, dict[str, Any]]) -> None:
    for line in text.split(";"):
        line = line.strip()
        if not line or "=" not in line:
            continue
        key, _, val = line.partition("=")
        code = key.strip().replace("v_", "", 1)
        raw = val.strip().strip('"')
        if not raw:
            continue
        parts = raw.split("~")
        if len(parts) < 38:
            continue
        symbol = parts[2].strip()
        if not re.fullmatch(r"\d{6}", symbol):
            symbol = code[2:] if len(code) >= 8 else ""
        if not symbol:
            continue
        price = _to_num(parts[3])
        prev_close = _to_num(parts[4])
        if price <= 0 or prev_close <= 0:
            continue
        vol_raw = _to_num(parts[6]) or _to_num(parts[36])
        amount = 0.0
        seg = str(parts[35] or "")
        if seg.count("/") >= 2:
            amount = _to_num(seg.split("/")[2])
        if amount <= 0:
            amount = _to_num(parts[37]) * 10000.0
        unit = 1.0
        if vol_raw > 0 and amount > 0 and price > 0:
            per = amount / vol_raw
            unit = 100.0 if abs(per - price * 100.0) < abs(per - price) else 1.0
        t = str(parts[30] or "").strip()
        quote_time = f"{t[8:10]}:{t[10:12]}:{t[12:14]}" if len(t) >= 14 else ""
        out[symbol] = {
            "symbol": symbol,
            "name": parts[1].strip(),
            "price": price,
            "prev_close": prev_close,
            "open": _to_num(parts[5]),
            "high": _to_num(parts[33]),
            "low": _to_num(parts[34]),
            "change_rate": _to_num(parts[32]),
            "volume": max(0.0, vol_raw * unit),
            "amount": amount,
            "quote_time": quote_time,
        }


def _fetch_chunk(codes: list[str]) -> str:
    last_err: Exception | None = None
    for attempt in range(2):
        try:
            r = requests.get(_QT_URL + ",".join(codes), headers=_QT_HEADERS, timeout=6)
            r.raise_for_status()
            r.encoding = "gbk"
            return r.text
        except Exception as exc:  # noqa: BLE001
            last_err = exc
            time.sleep(0.2 + 0.25 * attempt)
    raise RuntimeError(f"实时行情获取失败：{type(last_err).__name__}")


def fetch_quotes(symbols: list[str]) -> dict[str, dict[str, Any]]:
    """批量获取股票池最新报价（腾讯 qt 接口，每 60 只一组并发）。"""
    codes = [stock_detail.market_code(s) for s in symbols]
    chunks = [codes[i:i + _QT_CHUNK] for i in range(0, len(codes), _QT_CHUNK)]
    out: dict[str, dict[str, Any]] = {}
    if not chunks:
        return out
    workers = min(_QT_WORKERS, len(chunks))
    with ThreadPoolExecutor(max_workers=workers) as ex:
        texts = list(ex.map(_fetch_chunk, chunks))
    for text in texts:
        _parse_qt_text(text, out)
    return out


# ── 历史日 K 缓存（与盘中预选同口径：最近 120 个交易日，不含今日） ──

def _load_history(symbols: list[str], today: str) -> dict[str, tuple[np.ndarray, np.ndarray] | None]:
    if _HIST["day"] != today:
        _HIST["day"] = today
        _HIST["data"] = {}
        _EVAL_CACHE.clear()
    cache: dict[str, Any] = _HIST["data"]
    need = [s for s in symbols if s not in cache]
    if need:
        db_path = str(paths.db_path())
        with sqlite3.connect(db_path) as conn:
            dates = [
                r[0]
                for r in conn.execute(
                    "SELECT DISTINCT date FROM stock_daily WHERE date < ? ORDER BY date DESC LIMIT ?",
                    (today, bs_points._BARS),
                ).fetchall()
            ]
            if not dates:
                for sym in need:
                    cache[sym] = None
            else:
                min_date = dates[-1]
                for i in range(0, len(need), 200):
                    chunk = need[i:i + 200]
                    ph = ",".join("?" for _ in chunk)
                    rows = conn.execute(
                        "SELECT symbol, date, close, volume FROM stock_daily "
                        f"WHERE date >= ? AND date < ? AND symbol IN ({ph}) ORDER BY symbol, date",
                        [min_date, today, *chunk],
                    ).fetchall()
                    groups: dict[str, tuple[list[float], list[float]]] = {}
                    for sym, _d, close, vol in rows:
                        g = groups.setdefault(sym, ([], []))
                        g[0].append(float(close))
                        g[1].append(float(vol))
                    for sym in chunk:
                        g = groups.get(sym)
                        cache[sym] = (
                            (np.asarray(g[0], dtype=float), np.asarray(g[1], dtype=float))
                            if g
                            else None
                        )
    return cache


# ── 股票池（最近一次盘中预选结果） ──

def _pool_info() -> tuple[dict[str, Any] | None, str]:
    today = _fmt_ts(_now_ts(), "%Y-%m-%d")
    last = intraday.get_last()
    if not last:
        return None, "还没有盘中预选结果，请先到「盘中预选」运行一次获取今日股票池。"
    trade_date = str(last.get("trade_date") or "")
    gen = str(last.get("generated_at") or "")
    if trade_date != today and gen[:10] != today:
        return None, f"盘中预选结果不是今日的（扫描于 {gen or '未知时间'}），请先重新运行盘中预选。"
    stocks = last.get("stocks") or []
    if not stocks:
        return None, "今日盘中预选暂无命中股票，无法监控。"
    labels = {
        str(x.get("key")): str(x.get("label") or x.get("key"))
        for x in (last.get("strategies") or [])
    }
    pool: dict[str, dict[str, Any]] = {}
    for s in stocks:
        sym = str(s.get("symbol") or "").strip()
        if not sym:
            continue
        bs = s.get("bs") or {}
        pool[sym] = {
            "name": str(s.get("name") or ""),
            "strategies": [labels.get(str(k), str(k)) for k in (s.get("strategies") or [])],
            "b": bool(bs.get("b")),
            "s": bool(bs.get("s")),
        }
    if not pool:
        return None, "今日盘中预选暂无命中股票，无法监控。"
    return {
        "pool": pool,
        "generated_at": gen,
        "trade_date": trade_date or today,
        "last": last,
    }, ""


def _pool_public(info: dict[str, Any] | None, count: int) -> dict[str, Any] | None:
    if not info:
        return None
    return {
        "count": count,
        "generated_at": info.get("generated_at") or "",
        "trade_date": info.get("trade_date") or "",
    }


def _gen_ts(gen: str) -> float:
    try:
        return datetime.strptime(gen, "%Y-%m-%d %H:%M:%S").timestamp()
    except (TypeError, ValueError):
        return 0.0


# ── 快照 ──

def _snapshot(now_ts: float, *, new_ids: list[int] | None = None, session: dict[str, Any] | None = None) -> dict[str, Any]:
    today = _fmt_ts(now_ts, "%Y-%m-%d")
    with _LOCK:
        state = _STATE
        same_day = state["day"] == today
        events = [dict(e) for e in state["events"]] if same_day else []
        poll_count = state["poll_count"] if same_day else 0
        last_poll_at = state["last_poll_at"] if same_day else ""
        last_duration = state["last_duration_sec"] if same_day else 0.0
        last_error = state["last_error"]
        pool_meta = state["pool_meta"] if same_day else None
        evaluated = state["evaluated"] if same_day else 0
        missing = state["missing"] if same_day else 0
        baseline = state["baseline"] if same_day else ""
    events.sort(key=lambda e: (e["ts"], e["id"]), reverse=True)
    recent = [e for e in events if now_ts - float(e["ts"]) <= _RECENT_SEC + 1e-6]
    recent.sort(key=lambda e: (e["ts"], e["id"]), reverse=True)
    try:
        sess = session or intraday.session_status()
    except Exception:  # noqa: BLE001
        sess = {"allowed": False, "phase": "", "message": ""}
    return {
        "ok": True,
        "error": last_error,
        "message": state.get("last_message", ""),
        "time": _fmt_ts(now_ts, "%H:%M:%S"),
        "datetime": _fmt_ts(now_ts, "%Y-%m-%d %H:%M:%S"),
        "ts": round(now_ts, 3),
        "session": sess,
        "pool": pool_meta,
        "pool_error": "",
        "poll_count": poll_count,
        "last_poll_at": last_poll_at,
        "last_duration_sec": last_duration,
        "evaluated": evaluated,
        "missing": missing,
        "baseline": baseline,
        "events": events[:_MAX_EVENTS],
        "recent": recent,
        "new_event_ids": list(new_ids or []),
        "counts": {
            "recent_b": sum(1 for e in recent if e["type"] == "B"),
            "recent_s": sum(1 for e in recent if e["type"] == "S"),
            "today_b": sum(1 for e in events if e["type"] == "B"),
            "today_s": sum(1 for e in events if e["type"] == "S"),
        },
    }


def status() -> dict[str, Any]:
    """只读当前监控状态（不触发拉取行情）。"""
    now_ts = _now_ts()
    snap = _snapshot(now_ts, new_ids=[])
    info, err = _pool_info()
    if info:
        snap["pool"] = _pool_public(info, len(info["pool"]))
    else:
        snap["pool_error"] = err
        snap["pool"] = None
    return snap


# ── 刷新主流程 ──

def refresh() -> dict[str, Any]:
    """拉取股票池最新报价并重新计算 B/S，记录新触发事件。同一时间只允许一个刷新在执行。"""
    with _REFRESH_LOCK:
        return _do_refresh()


def _do_refresh() -> dict[str, Any]:
    t0 = time.time()
    now_ts = _now_ts()
    now = datetime.fromtimestamp(now_ts)
    today = now.strftime("%Y-%m-%d")
    try:
        session = intraday.session_status(now)
    except Exception:  # noqa: BLE001
        session = {"allowed": False, "phase": "", "message": ""}

    info, err = _pool_info()
    if err or not info:
        session = _safe_session(now, session)
        snap = _snapshot(now_ts, new_ids=[], session=session)
        snap.update({"ok": False, "error": err, "message": err, "pool": None, "new_event_ids": []})
        with _LOCK:
            _STATE["last_error"] = err
            _STATE["last_message"] = err
        return snap

    pool: dict[str, dict[str, Any]] = info["pool"]
    symbols = list(pool.keys())
    pool_public = _pool_public(info, len(pool))
    try:
        quotes = fetch_quotes(symbols)
        if not quotes:
            raise RuntimeError("实时行情返回为空，可能行情源暂不可用")
        history = _load_history(symbols, today)
    except Exception as exc:  # noqa: BLE001
        msg = str(exc) if str(exc).startswith("实时行情") else f"刷新失败：{exc}"
        snap = _snapshot(_now_ts(), new_ids=[], session=session)
        snap.update({"ok": False, "error": msg, "message": msg, "pool": pool_public, "new_event_ids": []})
        with _LOCK:
            _STATE["last_error"] = msg
            _STATE["last_message"] = msg
        return snap

    now_ts = _now_ts()
    now = datetime.fromtimestamp(now_ts)
    day_changed = _STATE["day"] != today
    if day_changed:
        with _LOCK:
            _STATE.update(
                {
                    "day": today,
                    "states": {},
                    "events": [],
                    "seq": 0,
                    "poll_count": 0,
                    "last_poll_ts": 0.0,
                    "last_poll_at": "",
                }
            )
        _EVAL_CACHE.clear()

    new_states: dict[str, dict[str, Any]] = {}
    missing = 0
    for sym in symbols:
        q = quotes.get(sym)
        h = history.get(sym)
        if not q or h is None or len(h[0]) < bs_points._MIN_BARS or q["volume"] <= 0:
            missing += 1
            continue
        hc, hv = h
        ratio = hc[-1] / q["prev_close"] if q["prev_close"] > 0 else 1.0
        if not (0.02 <= ratio <= 20.0):
            ratio = 1.0
        cached = _EVAL_CACHE.get(sym)
        if cached and cached[0] == q["price"] and cached[1] == q["volume"]:
            sig = cached[2]
        else:
            c = np.empty(len(hc) + 1, dtype=float)
            c[:-1] = hc
            c[-1] = q["price"] * ratio
            v = np.empty(len(hv) + 1, dtype=float)
            v[:-1] = hv
            v[-1] = q["volume"]
            sig = bs_points.evaluate_one(c, v)
            _EVAL_CACHE[sym] = (q["price"], q["volume"], sig)
        new_states[sym] = {
            "b": bool(sig["b"]),
            "s": bool(sig["s"]),
            "sig": sig,
            "price": q["price"],
            "change_rate": q["change_rate"],
            "name": q["name"] or (pool.get(sym) or {}).get("name") or "",
            "volume": q["volume"],
        }
    evaluated = len(new_states)
    duration = round(time.time() - t0, 2)

    baseline = "ok"
    new_ids: list[int] = []
    new_events: list[dict[str, Any]] = []
    reset_baseline = False
    primed = False

    with _LOCK:
        prev_states = dict(_STATE["states"])
        prev_ts = float(_STATE["last_poll_ts"] or 0.0)
        hour_now = now.strftime("%H:%M:%S")
        if not prev_states:
            gen_ts = _gen_ts(str(info.get("generated_at") or ""))
            if gen_ts and 0 <= now_ts - gen_ts <= _BASELINE_GAP_SEC:
                prev_states = {
                    sym: {"b": bool((pool.get(sym) or {}).get("b")), "s": bool((pool.get(sym) or {}).get("s"))}
                    for sym in new_states
                }
                prev_ts = gen_ts
                baseline = "primed"
                primed = True
            else:
                baseline = "first"
        elif prev_ts and now_ts - prev_ts > _BASELINE_GAP_SEC:
            baseline = "reset"
            reset_baseline = True
            prev_states = {}

        if prev_states:
            events = _STATE["events"]
            for sym, cur in new_states.items():
                prev = prev_states.get(sym)
                if not prev:
                    continue
                meta = pool.get(sym) or {}
                for typ in ("B", "S"):
                    key = "b" if typ == "B" else "s"
                    if not (cur[key] and not prev.get(key)):
                        continue
                    reason_key = "b_reason" if key == "b" else "s_reason"
                    reason = cur["sig"].get(reason_key) or ("满足统一买点条件" if typ == "B" else "满足统一卖点条件")
                    existing = None
                    for e in reversed(events):
                        if (
                            e["symbol"] == sym
                            and e["type"] == typ
                            and now_ts - float(e["ts"]) <= _EVENT_COOLDOWN_SEC
                        ):
                            existing = e
                            break
                    if existing is not None:
                        existing.update(
                            {
                                "ts": round(now_ts, 3),
                                "time": hour_now,
                                "datetime": now.strftime("%Y-%m-%d %H:%M:%S"),
                                "price": round(cur["price"], 3),
                                "change_rate": round(cur["change_rate"], 2),
                                "reason": reason,
                                "hits": int(existing.get("hits", 1)) + 1,
                            }
                        )
                        ev = existing
                    else:
                        _STATE["seq"] += 1
                        ev = {
                            "id": _STATE["seq"],
                            "day": today,
                            "ts": round(now_ts, 3),
                            "time": hour_now,
                            "datetime": now.strftime("%Y-%m-%d %H:%M:%S"),
                            "symbol": sym,
                            "name": cur["name"],
                            "type": typ,
                            "price": round(cur["price"], 3),
                            "change_rate": round(cur["change_rate"], 2),
                            "reason": reason,
                            "strategies": list(meta.get("strategies") or []),
                            "hits": 1,
                        }
                        events.append(ev)
                    new_ids.append(ev["id"])
                    new_events.append(ev)
            if len(events) > _MAX_EVENTS:
                del events[: len(events) - _MAX_EVENTS]

        if baseline == "first":
            message = f"已建立基线（{evaluated} 只），后续刷新开始记录新触发的 B/S"
        elif baseline == "reset":
            message = f"距上次刷新超过 3 分钟，已重新建立基线（{evaluated} 只）；期间触发未计入"
        elif new_events:
            b_new = sum(1 for e in new_events if e["type"] == "B")
            s_new = sum(1 for e in new_events if e["type"] == "S")
            message = f"本次新触发 {len(new_events)} 个信号（B {b_new} / S {s_new}）"
            if primed:
                message = "已用盘中预选结果作为基线；" + message
        elif primed:
            message = f"已用刚生成的盘中预选结果作为基线（{evaluated} 只），本次无新触发"
        else:
            message = "本次刷新无新触发"

        _STATE["states"] = {
            sym: {"b": v["b"], "s": v["s"]} for sym, v in new_states.items()
        }
        _STATE["last_poll_ts"] = now_ts
        _STATE["last_poll_at"] = now.strftime("%Y-%m-%d %H:%M:%S")
        _STATE["last_duration_sec"] = duration
        _STATE["poll_count"] = int(_STATE["poll_count"]) + 1
        _STATE["last_error"] = ""
        _STATE["pool_meta"] = pool_public
        _STATE["evaluated"] = evaluated
        _STATE["missing"] = missing
        _STATE["baseline"] = baseline
        _STATE["last_message"] = message
        _STATE["last_new_ids"] = new_ids

    snap = _snapshot(_now_ts(), new_ids=new_ids, session=session)
    snap["new_events"] = [dict(e) for e in new_events]
    snap["baseline_reset"] = reset_baseline
    return snap


def _safe_session(now: datetime, fallback: dict[str, Any] | None = None) -> dict[str, Any]:
    try:
        return intraday.session_status(now)
    except Exception:  # noqa: BLE001
        return fallback or {"allowed": False, "phase": "", "message": ""}
