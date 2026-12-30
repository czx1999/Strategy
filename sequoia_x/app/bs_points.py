"""B/S 点计算（统一成单一 B / S，仅计算展示，不写库、不推送）。

按四套通达信公式合并判断：
    公式① BOLLB / WIDTH 副图：B = CROSS(BOLLB, WIDTH)；
                              S = REF(BOLLB, 1) > 1 AND BOLLB < 1
    公式② BOLLB+MACD+MA90 选股：公式①的 B 且 MACD>=REF(MACD,1)、非连跌、C>MA90 且 MA90 向上
    公式③ 同公式②，趋势过滤改为 MA60
    公式④ 布林主图：B = BUY1 OR BUY2；S = SELL1 OR SELL2
        BUY1 = CROSS(BOLLB,0) AND MACD_UP
        BUY2 = CROSS(BOLLB,0.5) AND OBV_UP AND MACD_UP
        SELL1 = CROSS(1,BOLLB)；SELL2 = CROSS(0.5,BOLLB)

统一规则（与用户确认）：
    买点 B = 公式① / ④ 任一买入条件成立（公式②、③ 是公式①的趋势过滤加强版，只作为命中原因标注）
    卖点 S = 公式① / ④ 任一卖出条件成立（公式④ SELL1 已覆盖公式①的 S 条件）
其中 MID=MA(C,20)、TMP=STD(C,20) 为样本标准差（ddof=1），BOLLB=(C-下轨)/(上轨-下轨)，
WIDTH=0.6*(上轨-下轨)/MID；EMA 为递推式（adjust=False），与通达信一致。
"""

from __future__ import annotations

import sqlite3
from typing import Any

import numpy as np
import pandas as pd

_BARS = 120  # 覆盖 MA20 / MAOBV30 / EMA26 / MA90 预热
_MIN_BARS = 31  # 至少支撑 BOLLB / MACD / MAOBV(30)
_EMPTY_RULES: tuple[str, ...] = ()


def empty_signal() -> dict[str, Any]:
    return {
        "b": False,
        "s": False,
        "b_reason": "",
        "s_reason": "",
        "b_rules": [],
        "s_rules": [],
    }


def _ema(arr: np.ndarray, span: int) -> np.ndarray:
    return pd.Series(arr, dtype=float).ewm(span=span, adjust=False).mean().to_numpy()


def _shift(arr: np.ndarray, k: int = 1) -> np.ndarray:
    out = np.full(len(arr), np.nan, dtype=float)
    if len(arr) > k:
        out[k:] = arr[:-k]
    return out


def evaluate_series(c: np.ndarray, v: np.ndarray) -> dict[str, np.ndarray]:
    """对整段日线序列逐根计算两套公式的中间量与统一 B/S 布尔数组。"""
    c = np.asarray(c, dtype=float)
    v = np.asarray(v, dtype=float)
    n = len(c)
    s = pd.Series(c, dtype=float)

    mid = s.rolling(20).mean()
    std = s.rolling(20).std(ddof=1)
    span = 4.0 * std
    valid = (span > 0) & (mid > 0)
    bollb = ((s - (mid - 2.0 * std)) / span).where(valid)
    width = (0.6 * span / mid).where(valid)

    prev_b = bollb.shift(1)
    prev_w = width.shift(1)
    cross_bw = ((prev_b <= prev_w) & (bollb > width)).fillna(False).to_numpy(dtype=bool)
    s1 = ((prev_b > 1.0) & (bollb < 1.0)).fillna(False).to_numpy(dtype=bool)

    dif = _ema(c, 12) - _ema(c, 26)
    dea = _ema(dif, 9)
    macd = 2.0 * (dif - dea)
    macd_prev = _shift(macd, 1)
    macd_up = np.nan_to_num(macd > macd_prev, nan=False) & (dif > dea)
    macd_non_dec = np.nan_to_num(macd >= macd_prev, nan=False)

    sd = np.zeros(n, dtype=bool)
    if n >= 4:
        sd[3:] = (c[2:-1] < c[1:-2]) & (c[1:-2] < c[:-3])

    ma60 = s.rolling(60).mean()
    ma90 = s.rolling(90).mean()
    c_gt_ma90 = ((s > ma90) & (ma90 > ma90.shift(1))).fillna(False).to_numpy(dtype=bool)
    c_gt_ma60 = ((s > ma60) & (ma60 > ma60.shift(1))).fillna(False).to_numpy(dtype=bool)
    f2 = cross_bw & macd_non_dec & (~sd) & c_gt_ma90
    f3 = cross_bw & macd_non_dec & (~sd) & c_gt_ma60

    prev_c = np.concatenate([[c[0]], c[:-1]]) if n else c
    va = np.where(c > prev_c, v, np.where(c < prev_c, -v, 0.0))
    obv = np.cumsum(va)
    maobv = pd.Series(obv).rolling(30).mean().to_numpy()
    obv_up = np.nan_to_num(obv > maobv, nan=False)

    prev_b_arr = prev_b.to_numpy(dtype=float)
    bollb_arr = bollb.to_numpy(dtype=float)
    buy1 = np.nan_to_num((prev_b_arr <= 0.0) & (bollb_arr > 0.0), nan=False) & macd_up
    buy2 = (
        np.nan_to_num((prev_b_arr <= 0.5) & (bollb_arr > 0.5), nan=False)
        & obv_up
        & macd_up
    )
    sell1 = np.nan_to_num((prev_b_arr >= 1.0) & (bollb_arr < 1.0), nan=False)
    sell2 = np.nan_to_num((prev_b_arr >= 0.5) & (bollb_arr < 0.5), nan=False)

    unified_b = cross_bw | buy1 | buy2
    unified_s = s1 | sell1 | sell2
    return {
        "mid": mid.to_numpy(dtype=float),
        "top": (mid + 2.0 * std).to_numpy(dtype=float),
        "bottom": (mid - 2.0 * std).to_numpy(dtype=float),
        "bollb": bollb_arr,
        "width": width.to_numpy(dtype=float),
        "cross_bw": cross_bw,
        "b2_filter": f2,
        "b3_filter": f3,
        "buy1": buy1,
        "buy2": buy2,
        "s1": s1,
        "sell1": sell1,
        "sell2": sell2,
        "unified_b": unified_b,
        "unified_s": unified_s,
    }


_BUY_RULES: tuple[tuple[str, str], ...] = (
    ("cross_bw", "① BOLLB上穿WIDTH"),
    ("b2_filter", "② 趋势过滤通过（站上MA90且MA90向上）"),
    ("b3_filter", "③ 趋势过滤通过（站上MA60且MA60向上）"),
    ("buy1", "④ BUY1 收复下轨+MACD红柱放大"),
    ("buy2", "④ BUY2 站上中轨+OBV上行+MACD红柱放大"),
)
_SELL_RULES: tuple[tuple[str, str], ...] = (
    ("s1", "① 从上轨外回落带内"),
    ("sell1", "④ SELL1 跌破上轨"),
    ("sell2", "④ SELL2 跌破中轨MA20"),
)


def _rules_at(series: dict[str, np.ndarray], idx: int, keys: tuple[tuple[str, str], ...]) -> list[str]:
    return [label for key, label in keys if bool(series[key][idx])]


LEGEND = "统一规则：B = 公式① BOLLB上穿WIDTH 或 公式④ BUY1/BUY2；S = 公式① 从上轨外回落带内 或 公式④ 跌破上轨 / 跌破中轨 MA20"


def signal_at(series: dict[str, np.ndarray], idx: int) -> dict[str, Any]:
    """从 evaluate_series 的结果中取第 idx 根的统一 B/S 及原因。"""
    out = empty_signal()
    if idx < 0 or idx >= len(series["unified_b"]):
        return out
    out["b"] = bool(series["unified_b"][idx])
    out["s"] = bool(series["unified_s"][idx])
    if out["b"]:
        out["b_rules"] = _rules_at(series, idx, _BUY_RULES)
        out["b_reason"] = "；".join(out["b_rules"])
    if out["s"]:
        out["s_rules"] = _rules_at(series, idx, _SELL_RULES)
        out["s_reason"] = "；".join(out["s_rules"])
    return out


def evaluate_one(c: np.ndarray, v: np.ndarray) -> dict[str, Any]:
    """按统一规则计算最后一根 K 线的 B/S 信号及命中原因。"""
    c = np.asarray(c, dtype=float)
    v = np.asarray(v, dtype=float)
    if len(c) < _MIN_BARS or len(v) != len(c):
        return empty_signal()
    series = evaluate_series(c, v)
    return signal_at(series, len(c) - 1)


def compute_bs_points(
    symbols: list[str],
    db_path: str,
    extra_rows: list[dict[str, Any]] | None = None,
    latest_date: str | None = None,
    bars: int = _BARS,
) -> dict[str, dict[str, Any]]:
    """对指定股票列表计算 B/S 点；extra_rows 为盘中临时 K 线，不写入数据库。"""
    wanted = set(symbols)
    if not wanted:
        return {}
    with sqlite3.connect(db_path) as conn:
        dates = [
            r[0]
            for r in conn.execute(
                "SELECT DISTINCT date FROM stock_daily ORDER BY date DESC LIMIT ?", (bars,)
            ).fetchall()
        ]
        if not dates:
            return {}
        min_date = dates[-1]
        ordered = sorted(wanted)
        frames = []
        for i in range(0, len(ordered), 500):
            chunk = ordered[i:i + 500]
            ph = ",".join("?" for _ in chunk)
            frames.append(
                pd.read_sql(
                    "SELECT symbol, date, open, high, low, close, volume, turnover "
                    f"FROM stock_daily WHERE date >= ? AND symbol IN ({ph}) ORDER BY symbol, date",
                    conn,
                    params=[min_date, *chunk],
                )
            )
    df = pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()
    if df.empty:
        return {}
    for col in ("open", "high", "low", "close", "volume", "turnover"):
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")
    df = df.dropna(subset=["open", "high", "low", "close", "volume"])

    if extra_rows:
        extra = pd.DataFrame(extra_rows)
        if not extra.empty:
            extra = extra[extra["symbol"].isin(wanted)].copy()
            for col in ("open", "high", "low", "close", "volume", "turnover"):
                if col in extra.columns:
                    extra[col] = pd.to_numeric(extra[col], errors="coerce")
            extra = extra.dropna(subset=["open", "high", "low", "close", "volume"])
            if not extra.empty:
                df = pd.concat([df, extra], ignore_index=True)
                df = df.sort_values(["symbol", "date"]).reset_index(drop=True)

    out: dict[str, dict[str, Any]] = {}
    for symbol, sub in df.groupby("symbol", sort=False):
        if latest_date and str(sub["date"].iloc[-1]) != latest_date:
            continue
        out[str(symbol)] = evaluate_one(
            sub["close"].to_numpy(dtype=float), sub["volume"].to_numpy(dtype=float)
        )
    return out


def compute_intraday_events(
    hist_close: np.ndarray,
    hist_volume: np.ndarray,
    minutes: list[dict[str, Any]],
    ratio: float = 1.0,
) -> list[dict[str, Any]]:
    """对当日分时逐分钟回算统一 B/S 触发事件。

    hist_close / hist_volume 为今日之前的历史日线（后复权口径），minutes 每项需含
    time、index、price（真实未复权价）、cum_vol（截至该分钟累计成交量，股）。
    ratio 为「库内昨收 / 行情昨收」，用于把当分钟价格换算到后复权口径。

    事件锁定规则（用户确认的默认）：触发后保留；同一方向在未出现反向信号前不重复标记。
    """
    hc = np.asarray(hist_close, dtype=float)
    hv = np.asarray(hist_volume, dtype=float)
    if len(hc) < _MIN_BARS or len(hv) != len(hc) or not minutes:
        return []
    ratio = float(ratio or 1.0)
    if not (0.02 <= ratio <= 20.0):
        ratio = 1.0
    events: list[dict[str, Any]] = []
    active: str | None = None
    last_cum = 0.0
    for m in minutes:
        try:
            price = float(m.get("price") or 0.0)
        except (TypeError, ValueError):
            continue
        if not np.isfinite(price) or price <= 0:
            continue
        cum_vol = float(m.get("cum_vol") or 0.0)
        if not np.isfinite(cum_vol) or cum_vol <= 0:
            cum_vol = last_cum
        last_cum = cum_vol
        c = np.append(hc, price * ratio)
        v = np.append(hv, cum_vol)
        sig = evaluate_one(c, v)
        if sig["b"] and active != "B":
            active = "B"
            events.append(
                {
                    "time": m.get("time") or "",
                    "index": m.get("index"),
                    "price": round(price, 2),
                    "type": "B",
                    "reason": sig["b_reason"],
                    "rules": list(sig["b_rules"]),
                }
            )
        if sig["s"] and active != "S":
            active = "S"
            events.append(
                {
                    "time": m.get("time") or "",
                    "index": m.get("index"),
                    "price": round(price, 2),
                    "type": "S",
                    "reason": sig["s_reason"],
                    "rules": list(sig["s_rules"]),
                }
            )
    return events
