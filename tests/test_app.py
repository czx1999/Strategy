"""桌面应用模块单元测试（路径、状态、运行详情、统计信号、日期工具）。"""

from __future__ import annotations

import os
from datetime import datetime

import numpy as np
import pandas as pd
import pytest

from sequoia_x.app import analytics, paths, runner, state, updater


@pytest.fixture()
def app_data(tmp_path, monkeypatch):
    data_dir = tmp_path / "appdata"
    monkeypatch.setenv("SEQUOIA_APP_DATA", str(data_dir))
    monkeypatch.delenv("FEISHU_WEBHOOK_URL", raising=False)
    return data_dir


def test_ensure_data_ready_copies_seed_once(app_data, tmp_path, monkeypatch):
    seed = tmp_path / "seed"
    seed.mkdir()
    (seed / "sequoia_v2.db").write_bytes(b"db-seed")
    (seed / "stock_names.csv").write_text("symbol,name\n000001,平安银行\n", encoding="utf-8")
    (seed / "analytics_cache.json").write_text('{"fingerprint": "x"}', encoding="utf-8")
    monkeypatch.setattr(paths, "seed_dir", lambda: seed)

    target = paths.ensure_data_ready()
    assert target == app_data
    assert (app_data / "sequoia_v2.db").read_bytes() == b"db-seed"
    assert (app_data / "stock_names.csv").exists()
    assert (app_data / "analytics_cache.json").exists()

    # 已存在时不覆盖用户数据
    (app_data / "stock_names.csv").write_text("user-data", encoding="utf-8")
    paths.ensure_data_ready()
    assert (app_data / "stock_names.csv").read_text(encoding="utf-8") == "user-data"
    assert paths.db_path() == app_data / "sequoia_v2.db"


def test_config_roundtrip_and_permissions(app_data, monkeypatch):
    monkeypatch.setattr(paths, "seed_dir", lambda: app_data / "no-seed")
    cfg = state.load_config()
    assert cfg == {"webhook": "", "auto_push": True}

    state.update_webhook("https://example.invalid/hook/abc")
    cfg = state.load_config()
    assert cfg["webhook"] == "https://example.invalid/hook/abc"
    if os.name != "nt":
        assert (paths.config_path().stat().st_mode & 0o777) == 0o600

    state.save_config({"webhook": "", "auto_push": False})
    cfg = state.load_config()
    assert cfg["webhook"] == ""
    assert cfg["auto_push"] is False


def test_run_records_and_detail(app_data, monkeypatch):
    monkeypatch.setattr(paths, "seed_dir", lambda: app_data / "no-seed")
    counts = {
        "MaVolumeStrategy": ["000001", "000002"],
        "TripleVolumeStrategy": ["000002", "600000"],
    }
    meta = {
        "counts": {
            "MaVolumeStrategy": 2,
            "TurtleTradeStrategy": 0,
            "HighTightFlagStrategy": 0,
            "LimitUpShakeoutStrategy": 0,
            "UptrendLimitDownStrategy": 0,
            "RpsBreakoutStrategy": 0,
            "PrivatePlacementStrategy": 0,
            "TripleVolumeStrategy": 2,
        },
        "elapsed": {"MaVolumeStrategy": 1.2},
        "errors": {},
    }
    run_id = state.save_run("2026-12-18", counts, {"000001": "平安银行", "000002": "万科A"}, 2.5, meta)
    runs = state.list_runs(10)
    assert runs[0]["id"] == run_id
    assert runs[0]["total_matches"] == 4
    assert runs[0]["unique_count"] == 3
    assert runs[0]["pushed"] is False

    state.mark_pushed(run_id, 2)
    detail = runner.build_run_detail(run_id)
    assert detail["pushed"] is True
    assert detail["push_cards"] == 2
    assert detail["overlap_count"] == 1
    assert len(detail["strategies"]) == 8
    # 多策略共振排最前
    assert detail["stocks"][0]["symbol"] == "000002"
    assert detail["stocks"][0]["strategies"] == ["MaVolumeStrategy", "TripleVolumeStrategy"]
    assert detail["stocks"][0]["name"] == "万科A"
    assert detail["stocks"][1]["xueqiu"].startswith("https://xueqiu.com/S/")
    assert len(state.get_run(run_id)["counts"]) == 2
    assert state.get_run(99999) is None

    state.kv_set("k", "v")
    assert state.kv_get("k") == "v"


def test_strategy_labels_and_xueqiu_url(app_data):
    for key in runner.STRATEGY_ORDER:
        assert runner.label_of(key)
        meta = [m for m in runner.strategies_meta() if m["key"] == key][0]
        assert meta["reason"] and meta["short_reason"]
    assert runner.xueqiu_url("600519") == "https://xueqiu.com/S/SH600519"
    assert runner.xueqiu_url("000001") == "https://xueqiu.com/S/SZ000001"


def test_triple_volume_vectorized_signal():
    df = pd.DataFrame(
        {
            "symbol": ["000001"] * 4,
            "date": ["2026-12-15", "2026-12-16", "2026-12-17", "2026-12-18"],
            "open": [10.0, 10.2, 10.0, 10.5],
            "high": [10.5, 10.4, 10.6, 10.6],
            "low": [9.9, 10.0, 9.9, 10.4],
            "close": [10.1, 10.3, 10.4, 10.5],  # 第 3 天收阳且高于昨收
            "volume": [100.0, 120.0, 400.0, 150.0],  # 第 3 天 >= 3 倍于 120
            "turnover": [1_000_000.0] * 4,
        }
    )
    sig = analytics._compute_signals(df)
    assert sig["triple_volume"].tolist() == [False, False, True, False]
    assert set(sig.keys()) == {k for k, _ in analytics.TECH_STRATEGIES}


def test_latest_completed_target_and_spot_allowed():
    # 周一 15:02 后 → 当天；15:01 仍算上一交易日（周五）
    assert updater.latest_completed_target(datetime(2026, 12, 21, 15, 2)).isoformat() == "2026-12-21"
    assert updater.latest_completed_target(datetime(2026, 12, 21, 15, 1)).isoformat() == "2026-12-18"
    # 周五 15:05 后 → 当天
    assert updater.latest_completed_target(datetime(2026, 12, 18, 15, 30)).isoformat() == "2026-12-18"
    # 周五盘中 → 周四
    assert updater.latest_completed_target(datetime(2026, 12, 18, 10, 0)).isoformat() == "2026-12-17"
    # 周六 → 周五
    assert updater.latest_completed_target(datetime(2026, 12, 19, 9, 0)).isoformat() == "2026-12-18"
    assert updater._spot_allowed(datetime(2026, 12, 18, 15, 2)) is True
    assert updater._spot_allowed(datetime(2026, 12, 18, 15, 1)) is False
    assert updater._spot_allowed(datetime(2026, 12, 18, 10, 0)) is False
    assert updater._spot_allowed(datetime(2026, 12, 19, 10, 0)) is True


def test_validate_day_detects_problems(tmp_path):
    db = tmp_path / "t.db"
    import sqlite3

    with sqlite3.connect(db) as conn:
        conn.execute(
            "CREATE TABLE stock_daily (id INTEGER PRIMARY KEY AUTOINCREMENT, symbol TEXT, date TEXT, "
            "open REAL, high REAL, low REAL, close REAL, volume REAL, turnover REAL, UNIQUE(symbol, date))"
        )
        conn.executemany(
            "INSERT INTO stock_daily (symbol,date,open,high,low,close,volume,turnover) VALUES (?,?,?,?,?,?,?,?)",
            [
                ("000001", "2026-12-17", 10, 11, 9, 10.5, 100, 1000),
                ("000002", "2026-12-17", 10, 11, 9, 10.5, 100, 1000),
                ("000001", "2026-12-18", 10, 11, 9, 10.6, 100, 1000),
                ("000002", "2026-12-18", 10, 9, 11, 10.6, 100, 1000),  # high < low 异常
            ],
        )
    v = updater.validate_day(str(db), "2026-12-18")
    assert v["rows"] == 2
    assert v["prev_count"] == 2
    assert v["coverage"] == 1.0
    assert v["bad_ohlc"] == 1


def test_run_update_repairs_partial_target(tmp_path, monkeypatch):
    """目标日只有残缺的几行（上次中断/数据源异常）时，应清理后重新补齐，而不是误判“已是最新”。"""
    import sqlite3

    db = tmp_path / "u.db"
    with sqlite3.connect(db) as conn:
        conn.execute(
            "CREATE TABLE stock_daily (id INTEGER PRIMARY KEY AUTOINCREMENT, symbol TEXT, date TEXT, "
            "open REAL, high REAL, low REAL, close REAL, volume REAL, turnover REAL, UNIQUE(symbol, date))"
        )
        rows = []
        for sym in ("000001", "000002", "000003"):
            rows.append((sym, "2026-12-18", 10, 11, 9, 10.5, 100, 1000))
        rows.append(("000001", "2026-12-21", 10, 11, 9, 10.5, 100, 1000))  # 残缺目标日
        conn.executemany(
            "INSERT INTO stock_daily (symbol,date,open,high,low,close,volume,turnover) VALUES (?,?,?,?,?,?,?,?)",
            rows,
        )

    monkeypatch.setattr(updater, "probe_baostock", lambda: (False, "10001011", "blacklist"))
    calls = {}

    def fake_fill(db_path, target, allow_spot, emit, progress):
        calls["target"] = target
        calls["allow_spot"] = allow_spot
        updater._write_rows(
            db_path,
            [
                (sym, target, 10, 11, 9, 10.6, 100, 1000)
                for sym in ("000001", "000002", "000003")
            ],
        )
        return {"date": target, "status": "ok", "written": 3, "source": "spot"}

    monkeypatch.setattr(updater, "_fill_one_date", fake_fill)
    res = updater.run_update(db_path=str(db), now=datetime(2026, 12, 21, 15, 10))
    assert res["status"] == "ok"
    assert res["data_date_before"] == "2026-12-18"
    assert res["data_date_after"] == "2026-12-21"
    assert calls["target"] == "2026-12-21" and calls["allow_spot"] is True
    v = updater.validate_day(str(db), "2026-12-21")
    assert v["rows"] == 3 and v["coverage"] == 1.0
