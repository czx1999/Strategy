"""盘中 B/S 实时监控模块测试（全部使用假行情，不访问网络）。"""

from __future__ import annotations

from datetime import datetime

import numpy as np
import pytest

from sequoia_x.app import bs_monitor, bs_points


def _ts(text: str) -> float:
    return datetime.strptime(text, "%Y-%m-%d %H:%M:%S").timestamp()


@pytest.fixture()
def env(monkeypatch):
    clock = {"ts": _ts("2026-12-30 14:00:00")}
    quotes: dict[str, dict] = {}
    pool = {
        "trade_date": "2026-12-30",
        "generated_at": "2026-12-30 13:55:00",
        "strategies": [{"key": "S1", "label": "策略一"}],
        "stocks": [
            {"symbol": "000001", "name": "平安银行", "strategies": ["S1"], "bs": {"b": False, "s": False}},
            {"symbol": "000002", "name": "万科A", "strategies": ["S1"], "bs": {"b": False, "s": False}},
        ],
    }
    last = {"value": pool}

    def fake_eval(c, v):
        out = bs_points.empty_signal()
        px = float(c[-1])
        if px >= 12.0:
            out["b"] = True
            out["b_reason"] = "测试买点"
        if px <= 8.0:
            out["s"] = True
            out["s_reason"] = "测试卖点"
        return out

    hist = {
        "000001": (np.full(40, 10.0), np.full(40, 1000.0)),
        "000002": (np.full(40, 10.0), np.full(40, 1000.0)),
    }
    monkeypatch.setattr(bs_monitor, "_now_ts", lambda: clock["ts"])
    monkeypatch.setattr(bs_monitor, "fetch_quotes", lambda symbols: {k: quotes[k] for k in symbols if k in quotes})
    monkeypatch.setattr(bs_monitor, "_load_history", lambda symbols, today: {s: hist[s] for s in symbols})
    monkeypatch.setattr(bs_monitor.intraday, "get_last", lambda: last["value"])
    monkeypatch.setattr(bs_monitor.intraday, "session_status", lambda now=None: {"allowed": True, "phase": "交易中", "message": ""})
    monkeypatch.setattr(bs_monitor.bs_points, "evaluate_one", fake_eval)
    bs_monitor.reset_state()

    def set_quote(sym, price, chg=0.0, vol=200000.0):
        name = "平安银行" if sym == "000001" else "万科A"
        quotes[sym] = {
            "symbol": sym,
            "name": name,
            "price": price,
            "prev_close": 10.0,
            "change_rate": chg,
            "volume": vol,
        }

    def advance(sec: float):
        clock["ts"] += sec

    yield {"clock": clock, "quotes": quotes, "pool": pool, "last": last, "set_quote": set_quote, "advance": advance}
    bs_monitor.reset_state()


def test_parse_qt_text():
    parts = ["0"] * 40
    parts[1] = "浦发银行"
    parts[2] = "600000"
    parts[3] = "11.76"
    parts[4] = "11.37"
    parts[5] = "11.39"
    parts[6] = "724116"
    parts[30] = "20261230141719"
    parts[32] = "3.43"
    parts[33] = "11.76"
    parts[34] = "11.38"
    parts[36] = "724116"
    parts[37] = "83992"
    p688 = ["0"] * 40
    p688[1] = "三未信安"
    p688[2] = "688489"
    p688[3] = "63.49"
    p688[4] = "58.80"
    p688[5] = "59.68"
    p688[6] = "23726716"
    p688[30] = "20261230152000"
    p688[32] = "7.98"
    p688[33] = "70.00"
    p688[34] = "59.68"
    p688[35] = "63.49/23726716/1551798486"
    p688[36] = "23726716"
    p688[37] = "155180"
    text = 'v_sh600000="' + "~".join(parts) + '";\nv_sh688489="' + "~".join(p688) + '";\nv_sz000001="";'
    out: dict = {}
    bs_monitor._parse_qt_text(text, out)
    assert set(out) == {"600000", "688489"}
    q = out["600000"]
    assert q["name"] == "浦发银行"
    assert q["price"] == 11.76 and q["prev_close"] == 11.37
    assert q["change_rate"] == 3.43
    assert q["volume"] == 724116 * 100.0
    assert q["quote_time"] == "14:17:19"
    # 科创板成交量单位为股（不是手），不能乘 100
    q2 = out["688489"]
    assert q2["volume"] == 23726716.0 and q2["amount"] == 1551798486.0
    assert q2["quote_time"] == "15:20:00"


def test_infer_vol_unit_by_board():
    from sequoia_x.app import stock_detail

    # 主板：手（累计量 3343 手，成交额 380 万元，均价 11.39）
    assert stock_detail._infer_vol_unit(["0930 11.39 3343 3807677.00", "0931 11.51 20010 22912980.80"]) == 100.0
    # 科创板：股（累计量 546750 股，成交额 3263 万元，均价 59.68）
    assert stock_detail._infer_vol_unit(["0930 59.68 546750 32630040.00", "0931 62.50 2376042 144135257.00"]) == 1.0
    assert stock_detail._infer_vol_unit([]) == 100.0


def test_refresh_edges_recent_and_cooldown(env):
    setq, advance = env["set_quote"], env["advance"]
    setq("000001", 10.0)
    setq("000002", 10.0)
    first = bs_monitor.refresh()
    assert first["ok"] is True and first["baseline"] == "first"
    assert first["events"] == [] and first["recent"] == []
    assert first["evaluated"] == 2

    advance(10)
    setq("000001", 12.0, 20.0)
    setq("000002", 8.0, -20.0)
    r2 = bs_monitor.refresh()
    assert r2["baseline"] == "ok"
    types = {(e["symbol"], e["type"]) for e in r2["recent"]}
    assert types == {("000001", "B"), ("000002", "S")}
    assert r2["counts"]["recent_b"] == 1 and r2["counts"]["recent_s"] == 1
    assert r2["counts"]["today_b"] == 1 and r2["counts"]["today_s"] == 1
    b_ev = next(e for e in r2["recent"] if e["symbol"] == "000001")
    assert b_ev["reason"] == "测试买点" and b_ev["name"] == "平安银行"
    assert b_ev["strategies"] == ["策略一"]
    assert b_ev["time"] == "14:00:10" and b_ev["price"] == 12.0

    # 状态保持触发：不会重复记录
    advance(10)
    r3 = bs_monitor.refresh()
    assert r3["new_event_ids"] == [] and r3["events"] == r2["events"]
    assert len(r3["recent"]) == 2

    # 同一股票同方向 60 秒内反复触发：合并为一条并累加 hits
    advance(10)
    setq("000001", 10.0, 0.0)
    bs_monitor.refresh()
    advance(10)
    setq("000001", 12.5, 25.0)
    r5 = bs_monitor.refresh()
    b_rows = [e for e in r5["events"] if e["symbol"] == "000001" and e["type"] == "B"]
    assert len(b_rows) == 1 and b_rows[0]["hits"] == 2
    assert b_rows[0]["price"] == 12.5 and b_rows[0]["time"] == "14:00:40"
    assert len(r5["new_event_ids"]) == 1

    # 超过 60 秒后再次触发：记为一条新事件
    advance(10)
    setq("000001", 10.0, 0.0)
    bs_monitor.refresh()
    advance(60)
    setq("000001", 12.2, 22.0)
    r7 = bs_monitor.refresh()
    b_rows = [e for e in r7["events"] if e["symbol"] == "000001" and e["type"] == "B"]
    assert len(b_rows) == 2 and {e["hits"] for e in b_rows} == {1, 2}

    # 最近 1 分钟窗口：推进时间后旧事件退出 recent 但保留在今日记录
    env["clock"]["ts"] += 61
    snap = bs_monitor.status()
    assert [e["symbol"] for e in snap["recent"]] == []
    assert len(snap["events"]) == 3


def test_long_gap_resets_baseline(env):
    setq, advance = env["set_quote"], env["advance"]
    setq("000001", 10.0)
    setq("000002", 10.0)
    bs_monitor.refresh()
    advance(200)
    setq("000001", 12.0)
    r = bs_monitor.refresh()
    assert r["baseline"] == "reset"
    assert r["events"] == [] and "重新建立基线" in r["message"]
    # 重置后的下一次刷新可正常检测
    advance(10)
    setq("000001", 10.0)
    bs_monitor.refresh()
    advance(10)
    setq("000001", 12.0)
    r2 = bs_monitor.refresh()
    assert r2["baseline"] == "ok"
    assert [e["type"] for e in r2["recent"]] == ["B"]


def test_prime_from_fresh_intraday(env):
    setq = env["set_quote"]
    env["last"]["value"]["generated_at"] = "2026-12-30 13:59:30"
    env["last"]["value"]["stocks"][0]["bs"] = {"b": True, "s": False}
    setq("000001", 12.0)
    setq("000002", 10.0)
    r = bs_monitor.refresh()
    assert r["baseline"] == "primed"
    # 预选时已 B，第一次刷新仍 B：不记新触发
    assert r["events"] == []
    env["advance"](10)
    setq("000002", 8.0)
    r2 = bs_monitor.refresh()
    assert {(e["symbol"], e["type"]) for e in r2["recent"]} == {("000002", "S")}


def test_pool_errors(env):
    env["last"]["value"]["trade_date"] = "2026-12-29"
    env["last"]["value"]["generated_at"] = "2026-12-29 14:50:00"
    r = bs_monitor.refresh()
    assert r["ok"] is False and "不是今日" in r["error"]
    assert r["events"] == []
    st = bs_monitor.status()
    assert "不是今日" in st["pool_error"] and st["pool"] is None

    env["last"]["value"] = None
    r2 = bs_monitor.refresh()
    assert r2["ok"] is False and "还没有盘中预选结果" in r2["error"]

    env["last"]["value"] = {"trade_date": "2026-12-30", "generated_at": "2026-12-30 14:00:00", "stocks": []}
    r3 = bs_monitor.refresh()
    assert r3["ok"] is False and "暂无命中股票" in r3["error"]


def test_quote_failure_keeps_previous_events(env, monkeypatch):
    setq, advance = env["set_quote"], env["advance"]
    setq("000001", 10.0)
    setq("000002", 10.0)
    bs_monitor.refresh()
    advance(10)
    setq("000001", 12.0)
    r = bs_monitor.refresh()
    assert len(r["events"]) == 1

    def boom(symbols):
        raise RuntimeError("实时行情获取失败：ConnectionError")

    monkeypatch.setattr(bs_monitor, "fetch_quotes", boom)
    advance(10)
    r2 = bs_monitor.refresh()
    assert r2["ok"] is False and "实时行情获取失败" in r2["error"]
    assert len(r2["events"]) == 1
    assert r2["last_poll_at"] == "2026-12-30 14:00:10"
