"""选股执行、结果组装、飞书推送与概览统计。"""

from __future__ import annotations

import csv
import json
import os
import sqlite3
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Callable

from sequoia_x.app import custom, paths, state
from sequoia_x.core.config import Settings
from sequoia_x.notify.feishu import FeishuNotifier
from sequoia_x.strategy.base import BaseStrategy
from sequoia_x.strategy.high_tight_flag import HighTightFlagStrategy
from sequoia_x.strategy.limit_up_shakeout import LimitUpShakeoutStrategy
from sequoia_x.strategy.ma_volume import MaVolumeStrategy
from sequoia_x.strategy.private_placement import PrivatePlacementStrategy
from sequoia_x.strategy.rps_breakout import RpsBreakoutStrategy
from sequoia_x.strategy.triple_volume import TripleVolumeStrategy
from sequoia_x.strategy.turtle_trade import TurtleTradeStrategy
from sequoia_x.strategy.uptrend_limit_down import UptrendLimitDownStrategy

Emit = Callable[..., None]
Progress = Callable[[int, str], None]

STRATEGY_ORDER = [
    "MaVolumeStrategy",
    "TurtleTradeStrategy",
    "HighTightFlagStrategy",
    "LimitUpShakeoutStrategy",
    "UptrendLimitDownStrategy",
    "RpsBreakoutStrategy",
    "TripleVolumeStrategy",
    "VolumeMainForceBullStrategy",
    "PrivatePlacementStrategy",
]

STRATEGY_CLASSES: dict[str, type[BaseStrategy]] = {
    "MaVolumeStrategy": MaVolumeStrategy,
    "TurtleTradeStrategy": TurtleTradeStrategy,
    "HighTightFlagStrategy": HighTightFlagStrategy,
    "LimitUpShakeoutStrategy": LimitUpShakeoutStrategy,
    "UptrendLimitDownStrategy": UptrendLimitDownStrategy,
    "RpsBreakoutStrategy": RpsBreakoutStrategy,
    "PrivatePlacementStrategy": PrivatePlacementStrategy,
    "TripleVolumeStrategy": TripleVolumeStrategy,
}

LABELS = FeishuNotifier._STRATEGY_LABELS
REASONS = FeishuNotifier._STRATEGY_REASONS
SHORT_REASONS = FeishuNotifier._STRATEGY_SHORT_REASONS

FALLBACK_LABELS = {
    "MaVolumeStrategy": "均线放量",
    "TurtleTradeStrategy": "海龟突破",
    "HighTightFlagStrategy": "高窄旗形",
    "LimitUpShakeoutStrategy": "涨停洗盘",
    "UptrendLimitDownStrategy": "上升趋势跌停",
    "RpsBreakoutStrategy": "RPS突破",
    "PrivatePlacementStrategy": "定增公告",
    "TripleVolumeStrategy": "三倍量",
    "VolumeMainForceBullStrategy": "倍量主力多头",
}


def _noop(*_a: Any, **_k: Any) -> None:
    return None


def label_of(strategy: str) -> str:
    # 内置策略现在也可在「我的策略」中改名，优先读取策略库；未命中时回退默认标签
    if strategy.startswith("custom_") or strategy in STRATEGY_ORDER:
        meta = custom.meta_for_key(strategy)
        if meta:
            return meta["label"]
    if strategy in LABELS:
        return LABELS[strategy]
    if strategy in FALLBACK_LABELS:
        return FALLBACK_LABELS[strategy]
    return strategy.removesuffix("Strategy")


def _make_settings(webhook: str = "") -> Settings:
    return Settings(
        db_path=str(paths.db_path()),
        start_date="2024-01-01",
        feishu_webhook_url=webhook or "http://localhost/unused",
    )


def load_names() -> dict[str, str]:
    names: dict[str, str] = {}
    path = paths.names_path()
    if path.exists():
        try:
            with open(path, encoding="utf-8") as f:
                for row in csv.DictReader(f):
                    code = str(row.get("code", "")).strip()
                    name = str(row.get("name", "")).strip()
                    if code and name:
                        names[code] = name
        except Exception:
            pass
    return names


def xueqiu_url(symbol: str) -> str:
    if symbol.startswith("6"):
        return f"https://xueqiu.com/S/SH{symbol}"
    if symbol.startswith(("4", "8")):
        return f"https://xueqiu.com/S/BJ{symbol}"
    return f"https://xueqiu.com/S/SZ{symbol}"


# ── 推送 ──

def push_results(
    counts: dict[str, list[str]],
    names: dict[str, str],
    webhook: str,
    emit: Emit | None = None,
    custom_meta: dict[str, dict[str, str]] | None = None,
) -> int:
    """构建并推送汇总卡 + 明细卡，返回发送卡片数；失败抛异常。"""
    emit = emit or _noop
    if not webhook:
        raise RuntimeError("尚未配置飞书 Webhook，请先到「设置」中填写")

    ordered = {k: counts[k] for k in STRATEGY_ORDER if counts.get(k)}
    for k, v in counts.items():
        if k not in ordered and v:
            ordered[k] = v
    if not ordered:
        raise RuntimeError("没有可推送的选股结果")

    notifier = FeishuNotifier(_make_settings(webhook))
    notifier._custom_meta = custom_meta or {}
    # 预填全部名称缓存，避免推送时触发 baostock 名称查询（黑名单/慢）
    notifier._name_cache.update(names)
    payloads = [notifier._build_summary_card(ordered, names), *notifier._build_detail_cards(ordered, names)]

    import requests

    for index, payload in enumerate(payloads, start=1):
        try:
            resp = requests.post(
                webhook,
                data=json.dumps(payload),
                headers={"Content-Type": "application/json"},
                timeout=15,
            )
            data = resp.json()
        except Exception as exc:
            raise RuntimeError(f"飞书推送异常（卡片 {index}/{len(payloads)}）：{type(exc).__name__}") from exc
        if resp.status_code != 200 or data.get("code") != 0:
            raise RuntimeError(f"飞书推送失败（卡片 {index}/{len(payloads)}）：HTTP {resp.status_code}")
        emit(f"飞书卡片 {index}/{len(payloads)} 推送成功", "info")
    return len(payloads)


def push_run(run_id: int, emit: Emit | None = None) -> int:
    emit = emit or _noop
    run = state.get_run(run_id)
    if not run:
        raise RuntimeError(f"选股记录 #{run_id} 不存在")
    cfg = state.load_config()
    cfg_names = load_names()
    names = {**cfg_names, **run.get("names", {})}
    custom_meta = (run.get("meta") or {}).get("custom") or {}
    cards = push_results(run["counts"], names, cfg.get("webhook", ""), emit, custom_meta=custom_meta)
    state.mark_pushed(run_id, cards)
    return cards


# ── 选股执行 ──

def run_selection(
    emit: Emit | None = None,
    progress: Progress | None = None,
    push: bool = False,
) -> dict[str, Any]:
    """运行全部 9 个策略，保存运行记录，可选推送飞书。"""
    emit = emit or _noop
    progress = progress or _noop

    from sequoia_x.data.engine import DataEngine

    settings = _make_settings()
    engine = DataEngine(settings)
    names = load_names()

    with sqlite3.connect(str(paths.db_path())) as conn:
        row = conn.execute("SELECT MAX(date), COUNT(*) FROM stock_daily").fetchone()
    data_date = row[0] or ""
    total_rows = int(row[1] or 0)
    emit(f"数据日期：{data_date}，数据库共 {total_rows} 行", "info")

    t0 = time.time()
    counts: dict[str, list[str]] = {}
    count_map: dict[str, int] = {}
    elapsed: dict[str, float] = {}
    errors: dict[str, str] = {}
    ordered_results: dict[str, list[str]] = {}

    # 内置策略与自定义策略统一从策略库读取并按条件积木执行；删除/停用的策略不参与选股
    definitions = custom.enabled_strategies()
    strategy_meta: list[dict[str, Any]] = []
    custom_meta: dict[str, dict[str, str]] = {}
    for d in definitions:
        key = custom.strategy_key(d["id"])
        label = d["name"]
        reason = d.get("description") or d.get("summary") or "满足策略条件"
        short_reason = d.get("summary") or "满足策略条件"
        strategy_meta.append(
            {
                "key": key,
                "label": label,
                "reason": reason,
                "short_reason": short_reason,
                "custom": not bool(d.get("builtin")),
                "builtin": bool(d.get("builtin")),
            }
        )
        custom_meta[key] = {"label": label, "reason": reason, "short_reason": short_reason}

    n = len(definitions)
    emit(f"当前启用策略：{n} 个", "info")
    eval_res: dict[str, Any] = {}
    eval_error = ""
    if n:
        progress(3, f"执行策略（{n} 个）")
        emit(f"执行策略（{n} 个）", "info")
        try:
            eval_res = custom.evaluate_strategies(definitions)
        except Exception as exc:  # noqa: BLE001
            eval_error = f"{type(exc).__name__}: {exc}"
            emit(f"策略执行异常：{eval_error}", "warn")

    for idx, d in enumerate(definitions):
        key = custom.strategy_key(d["id"])
        sm = next((x for x in strategy_meta if x["key"] == key), {})
        label = sm.get("label", key)
        res = (eval_res.get("results") or {}).get(key) or {}
        if eval_error:
            errors[key] = eval_error
            selected: list[str] = []
            el = 0.0
        else:
            selected = list(res.get("symbols") or [])
            el = round(float(res.get("elapsed") or 0.0), 1)
            if res.get("error"):
                errors[key] = str(res["error"])
        elapsed[key] = el
        count_map[key] = len(selected)
        if selected:
            counts[key] = selected
            ordered_results[key] = selected
        emit(f"{label} 选出 {len(selected)} 只（{el:.1f}s）", "info")
        progress(
            int(3 + 85 * (idx + 1) / max(n, 1)),
            f"{label} 完成，选出 {len(selected)} 只",
        )

    duration = time.time() - t0
    meta: dict[str, Any] = {"counts": count_map, "elapsed": elapsed, "errors": errors, "defs": strategy_meta}
    if custom_meta:
        meta["custom"] = custom_meta
    progress(93, "保存选股记录")
    run_id = state.save_run(data_date, ordered_results, names, duration, meta=meta)
    emit(f"选股记录已保存（#{run_id}），耗时 {duration:.1f}s", "info")

    pushed = False
    push_cards = 0
    push_error = ""
    if push:
        cfg = state.load_config()
        if not cfg.get("webhook"):
            push_error = "尚未配置飞书 Webhook"
            emit(push_error, "warn")
        else:
            progress(96, "推送飞书")
            try:
                push_cards = push_run(run_id, emit)
                pushed = True
                emit(f"飞书推送成功，共 {push_cards} 张卡片", "info")
            except Exception as exc:
                push_error = str(exc)
                emit(push_error, "error")

    progress(100, "选股完成")
    detail = build_run_detail(run_id)
    detail["push_error"] = push_error
    return detail


# ── 结果组装 ──

def build_run_detail(run_id: int) -> dict[str, Any]:
    run = state.get_run(run_id)
    if not run:
        raise KeyError(f"run {run_id} not found")
    counts = run["counts"]
    names = run["names"]
    meta = run.get("meta") or {}
    counts_all = meta.get("counts") or {k: len(v) for k, v in counts.items()}
    elapsed = meta.get("elapsed") or {}
    errors = meta.get("errors") or {}

    custom_saved = meta.get("custom") or {}

    def _row_meta(key: str) -> tuple[str, str, str]:
        saved = custom_saved.get(key) or {}
        label = saved.get("label") or label_of(key)
        reason = saved.get("reason") or REASONS.get(key, "满足策略条件")
        short_reason = saved.get("short_reason") or SHORT_REASONS.get(key, "满足策略条件")
        return label, reason, short_reason

    strategy_rows = []
    saved_defs = meta.get("defs")
    if isinstance(saved_defs, list):
        for item in saved_defs:
            key = str(item.get("key") or "")
            if not key:
                continue
            cnt = int(counts_all.get(key, len(counts.get(key, []))))
            strategy_rows.append(
                {
                    "key": key,
                    "label": item.get("label") or label_of(key),
                    "count": cnt,
                    "elapsed": elapsed.get(key),
                    "reason": item.get("reason") or REASONS.get(key, "满足策略条件"),
                    "short_reason": item.get("short_reason") or SHORT_REASONS.get(key, "满足策略条件"),
                    "error": errors.get(key, ""),
                    "custom": bool(item.get("custom", key.startswith("custom_"))),
                    "builtin": bool(item.get("builtin", key in STRATEGY_ORDER)),
                }
            )
    else:
        # 旧版本历史记录没有保存策略清单，按内置策略顺序展示
        for key in STRATEGY_ORDER:
            cnt = int(counts_all.get(key, len(counts.get(key, []))))
            label, reason, short_reason = _row_meta(key)
            strategy_rows.append(
                {
                    "key": key,
                    "label": label,
                    "count": cnt,
                    "elapsed": elapsed.get(key),
                    "reason": reason,
                    "short_reason": short_reason,
                    "error": errors.get(key, ""),
                    "custom": False,
                }
            )
        for key in counts_all:
            if key not in STRATEGY_ORDER:
                label, reason, short_reason = _row_meta(key)
                strategy_rows.append(
                    {
                        "key": key,
                        "label": label,
                        "count": int(counts_all[key]),
                        "elapsed": elapsed.get(key),
                        "reason": reason,
                        "short_reason": short_reason,
                        "error": errors.get(key, ""),
                        "custom": key.startswith("custom_"),
                    }
                )

    saved_row_order = [row["key"] for row in strategy_rows]
    saved_label_map = {row["key"]: row["label"] for row in strategy_rows}
    symbol_map: dict[str, list[str]] = {}
    for strategy, symbols in counts.items():
        for sym in symbols:
            symbol_map.setdefault(sym, []).append(strategy)

    stocks = []
    for sym, strats in symbol_map.items():
        ordered = [s for s in saved_row_order if s in strats] + [s for s in strats if s not in saved_row_order]
        stocks.append(
            {
                "symbol": sym,
                "name": names.get(sym, ""),
                "strategies": ordered,
                "strategy_labels": [saved_label_map.get(s) or label_of(s) for s in ordered],
                "xueqiu": xueqiu_url(sym),
            }
        )
    stocks.sort(key=lambda x: (-len(x["strategies"]), x["symbol"]))

    return {
        "id": run["id"],
        "data_date": run["data_date"],
        "created_at": run["created_at"],
        "duration_sec": run["duration_sec"],
        "total_matches": run["total_matches"],
        "unique_count": run["unique_count"],
        "pushed": run["pushed"],
        "push_cards": run["push_cards"],
        "push_at": run["push_at"],
        "strategies": strategy_rows,
        "stocks": stocks,
        "overlap_count": sum(1 for s in stocks if len(s["strategies"]) >= 2),
    }


# ── 概览 ──

_OVERVIEW_CACHE: dict[str, Any] = {}


def invalidate_overview() -> None:
    _OVERVIEW_CACHE.clear()


def latest_data_date() -> str | None:
    db = paths.db_path()
    if not db.exists():
        return None
    try:
        with sqlite3.connect(str(db)) as conn:
            row = conn.execute("SELECT MAX(date) FROM stock_daily").fetchone()
            return row[0] if row and row[0] else None
    except Exception:
        return None


def overview() -> dict[str, Any]:
    db = paths.db_path()
    # 全表统计（COUNT(*) / COUNT(DISTINCT date)）在 360 万行上约 1.5~4s，按库文件与状态库变更做缓存；
    # 任务结束时会调用 invalidate_overview()，因此无需短 TTL，避免每隔 30 秒切换菜单卡一次。
    try:
        st = os.stat(db) if db.exists() else None
        sdb = paths.state_db_path()
        sst = os.stat(sdb) if sdb.exists() else None
        ckey = (
            (st.st_mtime_ns, st.st_size) if st else None,
            (sst.st_mtime_ns, sst.st_size) if sst else None,
            str(paths.data_dir()),
        )
    except Exception:
        ckey = None
    if ckey is not None:
        cached = _OVERVIEW_CACHE.get("key")
        if cached == ckey:
            out = json.loads(json.dumps(_OVERVIEW_CACHE["data"]))
            out["webhook_configured"] = bool(state.load_config().get("webhook"))
            return out
    info: dict[str, Any] = {
        "latest_date": None,
        "symbols": 0,
        "total_rows": 0,
        "min_date": None,
        "trading_days": 0,
        "db_size_mb": 0.0,
        "recent_days": [],
        "latest_run": None,
        "webhook_configured": bool(state.load_config().get("webhook")),
        "data_dir": str(paths.data_dir()),
    }
    if db.exists():
        info["db_size_mb"] = round(os.path.getsize(db) / 1024 / 1024, 1)
        with sqlite3.connect(str(db)) as conn:
            row = conn.execute(
                "SELECT MAX(date), MIN(date), COUNT(DISTINCT date), COUNT(*) FROM stock_daily"
            ).fetchone()
            info["latest_date"], info["min_date"], info["trading_days"], info["total_rows"] = (
                row[0],
                row[1],
                int(row[2] or 0),
                int(row[3] or 0),
            )
            if row[0]:
                info["symbols"] = int(
                    conn.execute(
                        "SELECT COUNT(DISTINCT symbol) FROM stock_daily WHERE date=?", (row[0],)
                    ).fetchone()[0]
                )
            recent = conn.execute(
                "SELECT date, COUNT(*), SUM(turnover)/1e8 FROM stock_daily "
                "WHERE date >= COALESCE(("
                "  SELECT MIN(date) FROM (SELECT DISTINCT date FROM stock_daily ORDER BY date DESC LIMIT 8)"
                "), '') "
                "GROUP BY date ORDER BY date DESC"
            ).fetchall()
        info["recent_days"] = [
            {"date": r[0], "rows": int(r[1]), "turnover_yi": round(float(r[2] or 0), 0)}
            for r in recent
        ]
        # 近 10 个交易日里的最大/最小只数，方便判断异常
        info["symbols_range"] = (
            [min(d["rows"] for d in info["recent_days"]), max(d["rows"] for d in info["recent_days"])]
            if info["recent_days"]
            else []
        )

    runs = state.list_runs(limit=1)
    if runs:
        r = runs[0]
        info["latest_run"] = {
            "id": r["id"],
            "data_date": r["data_date"],
            "created_at": r["created_at"],
            "total_matches": r["total_matches"],
            "unique_count": r["unique_count"],
            "pushed": r["pushed"],
            "counts": r["counts"],
            "strategy_count": len([1 for v in r["counts"].values() if v]),
        }
    if ckey is not None:
        _OVERVIEW_CACHE["key"] = ckey
        _OVERVIEW_CACHE["ts"] = time.time()
        _OVERVIEW_CACHE["data"] = json.loads(json.dumps(info))
    return info


def strategies_meta() -> list[dict[str, Any]]:
    """返回策略库中全部策略（内置 + 自定义，含已停用）的元数据。"""
    out = []
    for item in custom.list_strategies():
        builtin = bool(item.get("builtin"))
        out.append(
            {
                "key": item["key"],
                "label": item["name"],
                "reason": item.get("description") or item.get("summary") or "满足策略条件",
                "short_reason": item.get("summary") or "满足策略条件",
                "custom": not builtin,
                "builtin": builtin,
                "enabled": item.get("enabled", True),
            }
        )
    return out
