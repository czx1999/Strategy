"""盘中预选：交易时段用全市场实时快照构造「今日临时 K 线」，对启用策略即时求值。

定位与边界：
- 只作为收盘前的临时参考，结果随行情变化，14:30 后相对稳定；
- 不写入行情数据库、不保存历史选股记录、不推送飞书；
- 需要已经安装的行情库里有上一交易日及更早的完整日线；
- 交易时段：工作日 9:30–15:00（含午间休市，午休时快照为上午收盘数据）。
"""

from __future__ import annotations

import os
import sqlite3
import time
from datetime import datetime, time as dtime
from typing import Any, Callable

from sequoia_x.app import bs_points, custom, paths, updater

Emit = Callable[..., None]
Progress = Callable[[int, str], None]

_LAST: dict[str, Any] = {}


def _noop(*_args: Any, **_kwargs: Any) -> None:
    return None


def session_status(now: datetime | None = None) -> dict[str, Any]:
    """当前是否处于可做盘中预选的时段（只判断工作日与时间，不判断节假日）。"""
    now = now or datetime.now()
    t = now.time()
    trade_date = now.date().isoformat()
    if now.weekday() >= 5:
        return {
            "allowed": False,
            "phase": "休市",
            "message": "周末休市，盘中预选仅在交易日 9:30–15:00 可用",
            "trade_date": trade_date,
        }
    if t < dtime(9, 30):
        return {
            "allowed": False,
            "phase": "盘前",
            "message": "尚未开盘，9:30 开盘后才能使用盘中预选",
            "trade_date": trade_date,
        }
    if t > dtime(15, 0):
        return {
            "allowed": False,
            "phase": "收盘后",
            "message": "已收盘，请使用「仅选股」按完整收盘数据选股",
            "trade_date": trade_date,
        }
    if dtime(11, 30) < t < dtime(13, 0):
        return {
            "allowed": True,
            "phase": "午间休市",
            "message": "午间休市，当前快照为上午收盘数据",
            "trade_date": trade_date,
        }
    return {
        "allowed": True,
        "phase": "交易中",
        "message": "交易时段，实时快照持续变化",
        "trade_date": trade_date,
    }


def get_last() -> dict[str, Any] | None:
    return dict(_LAST) if _LAST else None


def clear_last() -> None:
    _LAST.clear()


def _snapshot_names(df: Any) -> dict[str, str]:
    out: dict[str, str] = {}
    try:
        if df is None or df.empty or "代码" not in df.columns:
            return out
        has_name = "名称" in df.columns
        for rec in df.to_dict("records"):
            raw = str(rec.get("代码", "")).strip()
            code = "".join(ch for ch in raw if ch.isdigit())[-6:]
            if len(code) == 6 and has_name:
                name = str(rec.get("名称", "")).strip()
                if name:
                    out[code] = name
    except Exception:  # noqa: BLE001
        pass
    return out


def _snapshot_quotes(df: Any) -> dict[str, dict[str, float]]:
    """从快照提取展示用的最新价与涨跌幅（未复权真实价格）。"""
    out: dict[str, dict[str, float]] = {}
    try:
        if df is None or df.empty or "代码" not in df.columns:
            return out
        for rec in df.to_dict("records"):
            raw = str(rec.get("代码", "")).strip()
            code = "".join(ch for ch in raw if ch.isdigit())[-6:]
            if len(code) != 6:
                continue
            price = rec.get("最新价", rec.get("现价"))
            chg = rec.get("涨跌幅")
            try:
                p = float(price) if price not in (None, "") else 0.0
            except (TypeError, ValueError):
                p = 0.0
            try:
                c = float(chg) if chg not in (None, "") else 0.0
            except (TypeError, ValueError):
                c = 0.0
            if p > 0:
                out[code] = {"price": p, "change_rate": c}
    except Exception:  # noqa: BLE001
        pass
    return out


def run_intraday(
    emit: Emit | None = None,
    progress: Progress | None = None,
    now: datetime | None = None,
    definitions: list[dict[str, Any]] | None = None,
    snapshot: Any | None = None,
    db_path: str | None = None,
) -> dict[str, Any]:
    """执行一次盘中预选。snapshot 可注入 DataFrame（测试用），默认拉取新浪实时快照。"""
    emit = emit or _noop
    progress = progress or _noop
    now = now or datetime.now()
    t0 = time.time()

    status = session_status(now)
    if not status["allowed"]:
        raise RuntimeError(status["message"])

    target = now.date().isoformat()
    db = str(db_path or paths.db_path())
    if not os.path.exists(db):
        raise RuntimeError("行情数据库不存在，请先更新数据")

    conn = sqlite3.connect(db)
    try:
        row = conn.execute("SELECT MAX(date) FROM stock_daily").fetchone()
    finally:
        conn.close()
    latest_date = str(row[0]) if row and row[0] else ""
    if not latest_date:
        raise RuntimeError("行情数据库为空，请先更新数据")
    if latest_date >= target:
        raise RuntimeError("今日行情已入库，请直接使用「仅选股」查看完整收盘结果")

    progress(5, "获取全市场实时快照")
    emit("获取全市场实时快照（新浪）...", "info")
    t_snap = time.time()
    if snapshot is None:
        try:
            snapshot = updater._fetch_spot()
        except Exception as exc:  # noqa: BLE001
            raise RuntimeError(f"实时行情获取失败：{type(exc).__name__}: {exc}") from exc
    snapshot_sec = round(time.time() - t_snap, 1)
    if snapshot is None or snapshot.empty:
        raise RuntimeError("实时行情为空，可能行情源暂不可用，请稍后重试")

    if updater._snapshot_is_stale(db, target, snapshot):
        raise RuntimeError("实时行情与上一交易日完全相同，当前可能不是交易日或行情尚未更新")

    progress(25, "整理实时快照")
    rows, bad = updater._build_spot_rows(db, target, snapshot)
    prev_count = updater._prev_day_count(db, target)
    if not rows:
        raise RuntimeError("实时快照没有可用行情，可能尚未开盘或行情源异常")
    coverage = len(rows) / prev_count if prev_count else 1.0
    if coverage < 0.5:
        raise RuntimeError(
            f"实时快照覆盖不足（{len(rows)}/{prev_count} 只），可能尚未开盘或行情源异常，请稍后重试"
        )
    if coverage < 0.85:
        emit(f"实时快照覆盖 {len(rows)}/{prev_count} 只（{coverage * 100:.1f}%），部分股票可能停牌或尚未成交", "warn")
    else:
        emit(f"实时快照覆盖 {len(rows)}/{prev_count} 只（{coverage * 100:.1f}%）", "info")

    extra_rows = [
        {
            "symbol": r[0],
            "date": r[1],
            "open": r[2],
            "high": r[3],
            "low": r[4],
            "close": r[5],
            "volume": r[6],
            "turnover": r[7],
        }
        for r in rows
    ]

    defs = definitions if definitions is not None else custom.enabled_strategies()
    if not defs:
        raise RuntimeError("没有启用的策略，请先在「我的策略」中启用至少一个策略")

    progress(45, f"计算盘中策略信号（{len(defs)} 个策略）")
    emit(f"开始计算盘中信号：{len(defs)} 个策略，{len(rows)} 只股票", "info")
    eval_res = custom.evaluate_strategies(
        defs,
        db_path=db,
        extra_rows=extra_rows,
        latest_date=target,
    )
    results = eval_res.get("results") or {}

    names = _load_names_safe()
    names.update(_snapshot_names(snapshot))
    quotes = _snapshot_quotes(snapshot)

    strategy_rows: list[dict[str, Any]] = []
    matched: dict[str, list[str]] = {}
    total_matches = 0
    for d in defs:
        key = custom.strategy_key(d["id"])
        res = results.get(key) or {}
        symbols = list(res.get("symbols") or [])
        matched[key] = symbols
        total_matches += len(symbols)
        strategy_rows.append(
            {
                "key": key,
                "label": d["name"],
                "count": len(symbols),
                "elapsed": res.get("elapsed"),
                "reason": d.get("description") or d.get("summary") or "满足策略条件",
                "short_reason": d.get("summary") or "满足策略条件",
                "error": res.get("error", ""),
                "custom": not bool(d.get("builtin")),
                "builtin": bool(d.get("builtin")),
            }
        )
        emit(f"{d['name']} 命中 {len(symbols)} 只", "info")

    labels = {x["key"]: x["label"] for x in strategy_rows}
    symbol_map: dict[str, list[str]] = {}
    for key in [s["key"] for s in strategy_rows]:
        for sym in matched.get(key, []):
            symbol_map.setdefault(sym, []).append(key)

    stocks: list[dict[str, Any]] = []
    for sym, strats in symbol_map.items():
        ordered = [k for k in labels if k in strats]
        q = quotes.get(sym) or {}
        stocks.append(
            {
                "symbol": sym,
                "name": names.get(sym, ""),
                "strategies": ordered,
                "strategy_labels": [labels[s] for s in ordered],
                "xueqiu": _xueqiu_url(sym),
                "price": q.get("price"),
                "change_rate": q.get("change_rate"),
            }
        )
    stocks.sort(key=lambda x: (-len(x["strategies"]), x["symbol"]))

    bs_map = bs_points.compute_bs_points(
        [s["symbol"] for s in stocks],
        db_path=db,
        extra_rows=extra_rows,
        latest_date=target,
    )
    for s in stocks:
        s["bs"] = bs_map.get(s["symbol"]) or bs_points.empty_signal()
    bs_b = sum(1 for s in stocks if s["bs"]["b"])
    bs_s = sum(1 for s in stocks if s["bs"]["s"])
    emit(f"B/S 点标注完成：B 点 {bs_b} 只，S 点 {bs_s} 只", "info")

    duration = round(time.time() - t0, 1)
    notice = (
        "本结果为盘中临时预选：以实时快照作为当日临时 K 线计算，成交量 / 成交额仅为盘中累计值，"
        "信号会随行情变化，建议 14:30 后复核；不写入历史记录、不推送飞书，收盘后请以「仅选股」的正式结果为准。"
    )
    if status["phase"] == "午间休市":
        notice = "当前为午间休市，快照为上午收盘数据；" + notice
    elif now.time() < dtime(10, 0):
        notice = "当前处于早盘初期，成交量尚未充分释放，盘中信号变化较大；" + notice

    result: dict[str, Any] = {
        "generated_at": now.strftime("%Y-%m-%d %H:%M:%S"),
        "trade_date": target,
        "data_date": latest_date,
        "phase": status["phase"],
        "session": status,
        "source": "sina_spot",
        "duration_sec": duration,
        "snapshot_sec": snapshot_sec,
        "snapshot_symbols": len(rows),
        "skipped": int(bad),
        "total_matches": total_matches,
        "unique_count": len(stocks),
        "overlap_count": sum(1 for s in stocks if len(s["strategies"]) >= 2),
        "strategies": strategy_rows,
        "stocks": stocks,
        "bs_b_count": bs_b,
        "bs_s_count": bs_s,
        "bs_legend": "统一规则：B = 公式① BOLLB上穿WIDTH 或 公式④ BUY1/BUY2；S = 公式① 从上轨外回落带内 或 公式④ 跌破上轨 / 跌破中轨 MA20",
        "notice": notice,
        "is_intraday": True,
    }
    _LAST.clear()
    _LAST.update(result)
    progress(100, "盘中预选完成")
    emit(f"盘中预选完成：命中 {total_matches} 条，去重 {len(stocks)} 只，耗时 {duration:.1f}s", "info")
    return result


def _load_names_safe() -> dict[str, str]:
    try:
        from sequoia_x.app.runner import load_names

        return load_names()
    except Exception:  # noqa: BLE001
        return {}


def _xueqiu_url(symbol: str) -> str:
    if symbol.startswith("6"):
        return f"https://xueqiu.com/S/SH{symbol}"
    if symbol.startswith(("4", "8")):
        return f"https://xueqiu.com/S/BJ{symbol}"
    return f"https://xueqiu.com/S/SZ{symbol}"
