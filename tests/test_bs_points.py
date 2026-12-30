"""统一 B/S 点模块测试：独立参考实现核对四套公式合并后的 B / S 与分时事件。"""

import sqlite3
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd

from sequoia_x.app import bs_points


def _reference(c: np.ndarray, v: np.ndarray) -> dict[str, tuple[bool, bool, list[str], list[str]]]:
    """向量化参考实现，与 evaluate_one 完全独立；返回每根的 (B, S, B_rules, S_rules)。"""
    c = np.asarray(c, dtype=float)
    v = np.asarray(v, dtype=float)
    n = len(c)
    s = pd.Series(c)
    mid = s.rolling(20).mean().to_numpy()
    std = s.rolling(20).std(ddof=1).to_numpy()
    span = 4.0 * std
    with np.errstate(divide="ignore", invalid="ignore"):
        bollb = (c - (mid - 2.0 * std)) / span
        width = 0.6 * span / mid
        bollb[(span <= 0) | (mid <= 0)] = np.nan
        width[(span <= 0) | (mid <= 0)] = np.nan

    dif = s.ewm(span=12, adjust=False).mean().to_numpy() - s.ewm(span=26, adjust=False).mean().to_numpy()
    dea = pd.Series(dif).ewm(span=9, adjust=False).mean().to_numpy()
    macd = 2.0 * (dif - dea)
    ma60 = s.rolling(60).mean().to_numpy()
    ma90 = s.rolling(90).mean().to_numpy()
    prev_c = np.concatenate([[c[0]], c[:-1]])
    va = np.where(c > prev_c, v, np.where(c < prev_c, -v, 0.0))
    obv = np.cumsum(va)
    maobv = pd.Series(obv).rolling(30).mean().to_numpy()

    out = []
    for i in range(n):
        pb = bollb[i - 1] if i > 0 else np.nan
        pw = width[i - 1] if i > 0 else np.nan
        b, w = bollb[i], width[i]
        if not np.isfinite(b) or not np.isfinite(pb):
            out.append((False, False, [], []))
            continue
        cross_bw = bool(pb <= pw and b > w)
        s1 = bool(pb > 1.0 and b < 1.0)
        macd_up = bool(i > 0 and macd[i] > macd[i - 1] and dif[i] > dea[i])
        macd_non_dec = bool(i > 0 and macd[i] >= macd[i - 1])
        sd = bool(i >= 3 and c[i - 1] < c[i - 2] and c[i - 2] < c[i - 3])
        f2 = bool(cross_bw and macd_non_dec and not sd and np.isfinite(ma90[i]) and c[i] > ma90[i] and ma90[i] > ma90[i - 1])
        f3 = bool(cross_bw and macd_non_dec and not sd and np.isfinite(ma60[i]) and c[i] > ma60[i] and ma60[i] > ma60[i - 1])
        buy1 = bool(pb <= 0.0 and b > 0.0 and macd_up)
        buy2 = bool(pb <= 0.5 and b > 0.5 and np.isfinite(maobv[i]) and obv[i] > maobv[i] and macd_up)
        sell1 = bool(pb >= 1.0 and b < 1.0)
        sell2 = bool(pb >= 0.5 and b < 0.5)
        b_rules = []
        if cross_bw:
            b_rules.append("① BOLLB上穿WIDTH")
        if f2:
            b_rules.append("② 趋势过滤通过（站上MA90且MA90向上）")
        if f3:
            b_rules.append("③ 趋势过滤通过（站上MA60且MA60向上）")
        if buy1:
            b_rules.append("④ BUY1 收复下轨+MACD红柱放大")
        if buy2:
            b_rules.append("④ BUY2 站上中轨+OBV上行+MACD红柱放大")
        s_rules = []
        if s1:
            s_rules.append("① 从上轨外回落带内")
        if sell1:
            s_rules.append("④ SELL1 跌破上轨")
        if sell2:
            s_rules.append("④ SELL2 跌破中轨MA20")
        out.append((bool(cross_bw or buy1 or buy2), bool(s1 or sell1 or sell2), b_rules, s_rules))
    return out


def _series(seed: int, length: int = 160) -> tuple[np.ndarray, np.ndarray]:
    rng = np.random.default_rng(seed)
    drift = rng.normal(0.0, 1.2, length)
    c = 100.0 + np.cumsum(drift) + 10.0 * np.sin(np.arange(length) / 6.0)
    for _ in range(3):
        idx = int(rng.integers(20, length - 5))
        c[idx:] += rng.choice([-1.0, 1.0]) * rng.uniform(4.0, 12.0)
    v = rng.integers(1_000_000, 5_000_000, length).astype(float)
    return c, v


def test_short_or_flat_series_return_empty():
    c, v = _series(1)
    empty = bs_points.empty_signal()
    assert bs_points.evaluate_one(c[:10], v[:10]) == empty
    flat_c = np.full(120, 10.0)
    assert bs_points.evaluate_one(flat_c, v[:120]) == empty
    assert bs_points.evaluate_one(c[:120], v[:100]) == empty


def test_matches_reference_across_many_series():
    for seed in range(150):
        c, v = _series(seed)
        ref = _reference(c, v)
        got = bs_points.evaluate_one(c, v)
        b, s, b_rules, s_rules = ref[-1]
        assert got["b"] == b, (seed, "b")
        assert got["s"] == s, (seed, "s")
        assert got["b_rules"] == b_rules, (seed, "b_rules", got["b_rules"], b_rules)
        assert got["s_rules"] == s_rules, (seed, "s_rules", got["s_rules"], s_rules)
        assert got["b_reason"] == "；".join(b_rules)
        assert got["s_reason"] == "；".join(s_rules)


def test_series_arrays_match_reference():
    for seed in range(30):
        c, v = _series(seed)
        ref = _reference(c, v)
        ser = bs_points.evaluate_series(c, v)
        for i in range(len(c)):
            assert bool(ser["unified_b"][i]) == ref[i][0], (seed, i, "b")
            assert bool(ser["unified_s"][i]) == ref[i][1], (seed, i, "s")


def test_all_signal_meanings_covered():
    seen = {"B": 0, "S": 0, "buy2": 0, "cross": 0, "f2": 0, "f3": 0, "sell1": 0, "sell2": 0}
    for seed in range(300):
        c, v = _series(seed, 220)
        ser = bs_points.evaluate_series(c, v)
        seen["B"] += int(ser["unified_b"].sum())
        seen["S"] += int(ser["unified_s"].sum())
        seen["buy2"] += int(ser["buy2"].sum())
        seen["cross"] += int(ser["cross_bw"].sum())
        seen["f2"] += int(ser["b2_filter"].sum())
        seen["f3"] += int(ser["b3_filter"].sum())
        seen["sell1"] += int(ser["sell1"].sum())
        seen["sell2"] += int(ser["sell2"].sum())
    assert all(v > 0 for v in seen.values()), seen


def test_cboundary_exact():
    """BOLLB 恰好等于 0.5 / 阈值时，CROSS 要求严格穿越，不应触发。"""
    c, v = _series(7)
    mid = float(np.mean(c[-20:]))
    c[-1] = mid
    got = bs_points.evaluate_one(c, v)
    assert got["b"] is False
    assert got["s"] is False


def test_compute_bs_points_with_intraday_rows():
    with tempfile.TemporaryDirectory(prefix="bs_pts_") as tmp:
        db = Path(tmp) / "mini.db"
        c, v = _series(3, length=130)
        dates = pd.bdate_range("2026-01-01", periods=130).strftime("%Y-%m-%d")
        df = pd.DataFrame(
            {
                "symbol": "000001",
                "date": dates,
                "open": c,
                "high": c + 1.0,
                "low": c - 1.0,
                "close": c,
                "volume": v,
                "turnover": c * v,
            }
        )
        with sqlite3.connect(db) as conn:
            df.to_sql("stock_daily", conn, index=False)

        c2 = np.append(c, c[-1] + 3.0)
        v2 = np.append(v, v[-1] * 1.2)
        extra = [{"symbol": "000001", "date": "2026-07-01", "open": c2[-1], "high": c2[-1] + 1.0,
                  "low": c2[-1] - 1.0, "close": c2[-1], "volume": v2[-1], "turnover": c2[-1] * v2[-1]}]
        res = bs_points.compute_bs_points(["000001"], str(db), extra_rows=extra, latest_date="2026-07-01")
        assert "000001" in res
        exp = bs_points.evaluate_one(c2, v2)
        assert res["000001"]["b"] == exp["b"]
        assert res["000001"]["s"] == exp["s"]
        assert bs_points.compute_bs_points([], str(db)) == {}


def test_intraday_events_latch_and_alternate(monkeypatch):
    """分时事件：状态首次触发记录一次；同向不重复，出现反向信号后才记下一个。"""
    script = {
        0: (False, False),
        1: (True, False),
        2: (True, False),
        3: (False, False),
        4: (True, False),   # 中间未出现 S，同向不重复记 B
        5: (False, True),
        6: (False, True),
        7: (True, False),
    }

    def fake_eval(c, v):
        idx = int(round((float(c[-1]) - 10.0) / 0.01))
        b, s = script.get(idx, (False, False))
        return {"b": b, "s": s, "b_reason": "买因" if b else "", "s_reason": "卖因" if s else "",
                "b_rules": ["买因"] if b else [], "s_rules": ["卖因"] if s else []}

    monkeypatch.setattr(bs_points, "evaluate_one", fake_eval)
    hist_c = np.full(50, 10.0)
    hist_v = np.full(50, 1e6)
    minutes = [{"time": f"09:{30+i}", "index": i, "price": 10 + i * 0.01, "cum_vol": 1e6 * (i + 1)} for i in range(9)]
    events = bs_points.compute_intraday_events(hist_c, hist_v, minutes)
    assert [(e["index"], e["type"]) for e in events] == [(1, "B"), (5, "S"), (7, "B")]
    assert [e["reason"] for e in events] == ["买因", "卖因", "买因"]
    assert events[0]["price"] == 10.01


def test_intraday_events_guard_empty():
    assert bs_points.compute_intraday_events(np.array([1.0] * 10), np.array([1.0] * 10), []) == []
    assert bs_points.compute_intraday_events(np.array([1.0] * 10), np.array([1.0] * 10), [{"time": "09:30", "price": 1.0}]) == []
