"""策略历史统计：向量化复现 7 个技术策略的历史信号，统计 t+1 开盘买入后的表现。

口径（与人工回测保持一致）：
- 信号日 t 收盘后选出；t+1 开盘价买入（A 股 T+1，当天不能卖）；
- 分别持有到 t+1 / t+2 / t+3 / t+4 收盘卖出，统计胜率、平均、中位数；
- 定增公告策略依赖实时公告源，无历史信号，不参与统计。
"""

from __future__ import annotations

import json
import sqlite3
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Callable

import numpy as np
import pandas as pd

from sequoia_x.app import paths, state

Emit = Callable[..., None]

CACHE_VERSION = "v2"

TECH_STRATEGIES: list[tuple[str, str]] = [
    ("ma_volume", "MaVolumeStrategy"),
    ("turtle", "TurtleTradeStrategy"),
    ("high_tight_flag", "HighTightFlagStrategy"),
    ("limit_up_shakeout", "LimitUpShakeoutStrategy"),
    ("uptrend_limit_down", "UptrendLimitDownStrategy"),
    ("rps_breakout", "RpsBreakoutStrategy"),
    ("triple_volume", "TripleVolumeStrategy"),
]

WINDOWS = [
    ("1m", "近1月", 30),
    ("3m", "近3月", 90),
    ("1y", "近1年", 365),
    ("all", "全部", None),
]


def _noop(*_a: Any, **_k: Any) -> None:
    return None


def _db_fingerprint(db: str | Path) -> tuple[str, str]:
    with sqlite3.connect(str(db)) as conn:
        row = conn.execute("SELECT MAX(date), COUNT(*) FROM stock_daily").fetchone()
    latest = row[0] or ""
    full = f"{latest}:{int(row[1] or 0)}:{CACHE_VERSION}"
    return latest, full


def _compute_signals(df: pd.DataFrame) -> dict[str, np.ndarray]:
    """按 7 个策略的代码原条件向量化复现历史信号。返回 {key: bool 数组}。"""
    sym_vals = df["symbol"].to_numpy()
    g = df.groupby("symbol", sort=False)
    n_bars = g.cumcount().to_numpy() + 1

    def roll(col: str, w: int, how: str, minp: int | None = None) -> np.ndarray:
        r = g[col].rolling(w, min_periods=minp if minp is not None else w).agg(how)
        out = np.full(len(df), np.nan)
        out[r.index.get_level_values(1).to_numpy()] = r.to_numpy()
        return out

    def lag(arr: np.ndarray, k: int) -> np.ndarray:
        return pd.Series(arr).groupby(sym_vals, sort=False).shift(k).to_numpy()

    o = df["open"].to_numpy()
    h = df["high"].to_numpy()
    l = df["low"].to_numpy()
    c = df["close"].to_numpy()
    v = df["volume"].to_numpy()
    amt = df["turnover"].to_numpy()

    sig: dict[str, np.ndarray] = {}

    # 1 均线放量
    ma5 = roll("close", 5, "mean")
    ma20 = roll("close", 20, "mean")
    vma20 = roll("volume", 20, "mean")
    sig["ma_volume"] = (
        (n_bars >= 20) & (lag(ma5, 1) < lag(ma20, 1)) & (ma5 > ma20) & (v > vma20 * 1.5)
    )

    # 2 海龟突破
    high_20 = lag(roll("high", 20, "max"), 1)
    sig["turtle"] = (
        (n_bars >= 21) & (c > high_20) & (amt > 100_000_000) & (c > o) & (c > lag(c, 1))
    )

    # 3 高窄旗形
    h40 = roll("high", 40, "max")
    l40 = roll("low", 40, "min")
    h10 = roll("high", 10, "max")
    l10 = roll("low", 10, "min")
    vma20_prev = lag(roll("volume", 20, "mean"), 1)
    sig["high_tight_flag"] = (
        (n_bars >= 40)
        & (h40 / l40 > 1.6)
        & (h10 / l10 < 1.15)
        & (l10 >= h40 * 0.8)
        & (v < vma20_prev * 0.6)
    )

    # 4 涨停洗盘
    c1, c2, v1 = lag(c, 1), lag(c, 2), lag(v, 1)
    sig["limit_up_shakeout"] = (
        (n_bars >= 3) & (c1 >= c2 * 1.095) & (c < o) & (v > v1 * 2.0) & (l >= c1)
    )

    # 5 上升趋势跌停
    ma20b = roll("close", 20, "mean")
    ma60b = roll("close", 60, "mean")
    vma20b = roll("volume", 20, "mean")
    p_ma20, p_ma60, p_c = lag(ma20b, 1), lag(ma60b, 1), lag(c, 1)
    valid = (n_bars >= 60) & ~np.isnan(p_ma20) & ~np.isnan(p_ma60) & ~np.isnan(vma20b)
    sig["uptrend_limit_down"] = (
        valid & (p_ma20 > p_ma60) & (c <= p_c * 0.905) & (v > vma20b * 2.0)
    )

    # 6 RPS 突破
    pct = c / lag(c, 120) - 1
    tmp = pd.DataFrame({"date": df["date"].to_numpy(), "_pct": pct})
    rps = tmp.groupby("date", sort=False)["_pct"].rank(pct=True).to_numpy() * 100
    roll_high = roll("high", 120, "max", minp=60)
    sig["rps_breakout"] = (~np.isnan(pct)) & (rps >= 90) & (c >= roll_high * 0.90)

    # 7 三倍量：今日量 >= 昨日量*3，收阳，收盘高于昨收
    prev_v = lag(v, 1)
    sig["triple_volume"] = (
        (n_bars >= 2)
        & (prev_v > 0)
        & (v >= prev_v * 3.0)
        & (c > o)
        & (c > lag(c, 1))
    )

    return sig


def _summarize(vals: np.ndarray) -> dict[str, float | int]:
    vals = vals[np.isfinite(vals)]
    n = int(len(vals))
    if n == 0:
        return {"n": 0, "win": None, "avg": None, "median": None}
    return {
        "n": n,
        "win": round(float((vals > 0).mean() * 100), 1),
        "avg": round(float(vals.mean() * 100), 2),
        "median": round(float(np.median(vals) * 100), 2),
    }


def compute_analytics(db_path: str | Path | None = None, emit: Emit | None = None) -> dict[str, Any]:
    """计算全部技术策略历史表现，返回结构化结果（不写缓存）。"""
    from sequoia_x.app.runner import label_of

    emit = emit or _noop
    t0 = time.time()
    db = str(db_path or paths.db_path())
    conn = sqlite3.connect(db)
    df = pd.read_sql(
        "SELECT symbol,date,open,high,low,close,volume,turnover FROM stock_daily ORDER BY symbol,date",
        conn,
    )
    conn.close()
    df["date"] = df["date"].astype(str)
    for col in ["open", "high", "low", "close", "volume", "turnover"]:
        df[col] = pd.to_numeric(df[col], errors="coerce")
    n_rows = len(df)
    sym_vals = df["symbol"].to_numpy()
    dates_all = df["date"].to_numpy()
    emit(f"统计：已载入 {n_rows} 行，{df['symbol'].nunique()} 只股票，{df['date'].nunique()} 个交易日", "info")

    sig = _compute_signals(df)
    latest_date = str(df["date"].max())

    # 矩阵化计算收益
    wide_o = df.pivot(index="date", columns="symbol", values="open")
    wide_c = df.pivot(index="date", columns="symbol", values="close")
    date_list = list(wide_o.index)
    date_pos = {d: i for i, d in enumerate(date_list)}
    sym_list = list(wide_o.columns)
    sym_pos = {s: i for i, s in enumerate(sym_list)}
    O = wide_o.to_numpy(dtype=float)
    C = wide_c.to_numpy(dtype=float)
    D = len(date_list)

    max_dt = pd.Timestamp(latest_date)
    window_cuts: dict[str, str | None] = {}
    for wkey, _label, days in WINDOWS:
        window_cuts[wkey] = None if days is None else (max_dt - pd.Timedelta(days=days)).strftime("%Y-%m-%d")

    strategies_out: dict[str, Any] = {}
    for skey, class_name in TECH_STRATEGIES:
        mask = sig[skey]
        pos = np.where(mask)[0]
        ds = dates_all[pos]
        ss = sym_vals[pos]
        r = np.array([date_pos[d] for d in ds], dtype=int)
        cc = np.array([sym_pos[s] for s in ss], dtype=int)
        exits: dict[str, np.ndarray] = {}
        for k in range(1, 5):
            arr = np.full(len(r), np.nan)
            rk = r + k
            ok = rk < D
            row_idx = np.where(ok)[0]
            entry = O[r[row_idx] + 1, cc[row_idx]]
            exit_c = C[rk[row_idx], cc[row_idx]]
            good = np.isfinite(entry) & np.isfinite(exit_c) & (entry > 0) & (exit_c > 0)
            idx = row_idx[good]
            arr[idx] = exit_c[good] / entry[good] - 1
            exits[f"d{k}"] = arr

        win_out: dict[str, Any] = {}
        for wkey, _label, _days in WINDOWS:
            cut = window_cuts[wkey]
            sel = np.ones(len(r), dtype=bool) if cut is None else (ds >= cut)
            n_sig = int(sel.sum())
            stat = {}
            for k in range(1, 5):
                stat[f"d{k}"] = _summarize(exits[f"d{k}"][sel])
            win_out[wkey] = {"signals": n_sig, **stat}
        strategies_out[skey] = {
            "key": skey,
            "label": label_of(class_name),
            "class": class_name,
            "total_signals": int(len(pos)),
            "latest_date_signals": int(mask[dates_all == latest_date].sum()),
            "windows": win_out,
        }
        emit(
            f"统计：{label_of(class_name)} 完成（全区间信号 {len(pos)} 条）",
            "info",
        )

    result = {
        "fingerprint": _db_fingerprint(db)[1],
        "data_date": latest_date,
        "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "elapsed_sec": round(time.time() - t0, 1),
        "windows": [{"key": k, "label": lab, "days": d, "start": window_cuts[k]} for k, lab, d in WINDOWS],
        "strategies": strategies_out,
        "notes": [
            "信号日 t 收盘后选出，t+1 开盘价买入（T+1，当天不能卖出）。",
            "d1 = 持有到 t+1 收盘（当日走势参考，当天不可卖）；d2/d3/d4 = 持有到 t+2/t+3/t+4 收盘卖出。",
            "收益为毛利，未扣交易成本与滑点；历史规律不代表未来收益。",
            "定增公告策略依赖实时公告源，无历史信号，不参与统计。",
        ],
    }
    return result


def get_analytics(
    force: bool = False,
    db_path: str | Path | None = None,
    emit: Emit | None = None,
) -> dict[str, Any]:
    """读取缓存的统计结果；指纹变化或 force 时重新计算并写缓存。"""
    emit = emit or _noop
    db = str(db_path or paths.db_path())
    cache_path = paths.analytics_cache_path()
    latest, full_fp = _db_fingerprint(db)

    if not force and cache_path.exists():
        try:
            cached = json.loads(cache_path.read_text(encoding="utf-8"))
            if cached.get("fingerprint") == full_fp:
                return cached
        except Exception:
            pass

    emit("策略统计：开始计算历史信号与收益（首次约 30~60 秒）...", "info")
    result = compute_analytics(db, emit)
    try:
        cache_path.parent.mkdir(parents=True, exist_ok=True)
        tmp = cache_path.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(result, ensure_ascii=False), encoding="utf-8")
        tmp.replace(cache_path)
    except Exception as exc:
        emit(f"统计缓存写入失败：{type(exc).__name__}", "warn")
    return result
