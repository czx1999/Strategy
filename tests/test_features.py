"""龙虎榜与自定义策略（条件积木）单元测试。"""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

import pytest

from sequoia_x.app import custom, intraday, lhb, paths


@pytest.fixture()
def app_data(tmp_path, monkeypatch):
    data_dir = tmp_path / "appdata"
    monkeypatch.setenv("SEQUOIA_APP_DATA", str(data_dir))
    return data_dir


# ── 龙虎榜 ──

def test_lhb_board_label():
    assert lhb.board_label("日涨幅偏离值达到7%的前5只证券") == "日涨幅偏离7%"
    assert lhb.board_label("连续三个交易日内，跌幅偏离值累计达到20%的证券") == "3日跌幅偏离20%"
    assert lhb.board_label("日换手率达到20%的前5只证券") == "日换手20%"
    assert lhb.board_label("日振幅值达到15%的前5只证券") == "日振幅15%"


def test_lhb_top_seats_keeps_same_name_rows():
    items = [
        {"full": "机构专用", "name": "机构专用", "buy": 300.0, "sell": 0.0, "net": 300.0},
        {"full": "机构专用", "name": "机构专用", "buy": 200.0, "sell": 0.0, "net": 200.0},
        {"full": "机构专用", "name": "机构专用", "buy": 200.0, "sell": 0.0, "net": 200.0},  # 完全重复行
        {"full": "深股通专用", "name": "深股通专用", "buy": 100.0, "sell": 50.0, "net": 50.0},
    ]
    top = lhb._top_seats(items, "buy", n=5)
    assert [x["buy"] for x in top] == [300.0, 200.0, 100.0]
    assert len(top) == 3


def test_lhb_assemble_day_multiple_boards():
    details = [
        {
            "SECURITY_CODE": "2467",
            "SECURITY_NAME_ABBR": "二六三",
            "CLOSE_PRICE": 7.41,
            "CHANGE_RATE": -9.96,
            "TURNOVERRATE": 12.3,
            "SECUCODE": "002467.SZ",
            "EXPLANATION": "日跌幅偏离值达到7%的前5只证券",
            "EXPLAIN": "普通席位卖出",
            "BILLBOARD_NET_AMT": -1.2e8,
            "BILLBOARD_BUY_AMT": 2e8,
            "BILLBOARD_SELL_AMT": 3.2e8,
        },
        {
            "SECURITY_CODE": "002467",
            "SECURITY_NAME_ABBR": "二六三",
            "CLOSE_PRICE": 7.41,
            "CHANGE_RATE": -9.96,
            "TURNOVERRATE": 12.3,
            "SECUCODE": "002467.SZ",
            "EXPLANATION": "连续三个交易日内，跌幅偏离值累计达到20%的证券",
            "EXPLAIN": "3日榜单",
            "BILLBOARD_NET_AMT": -2.0e8,
            "BILLBOARD_BUY_AMT": 1e8,
            "BILLBOARD_SELL_AMT": 3e8,
        },
        {
            "SECURITY_CODE": "000001",
            "SECURITY_NAME_ABBR": "平安银行",
            "CLOSE_PRICE": 12.5,
            "CHANGE_RATE": 10.0,
            "TURNOVERRATE": 8.0,
            "SECUCODE": "000001.SZ",
            "EXPLANATION": "日涨幅偏离值达到7%的前5只证券",
            "EXPLAIN": "",
            "BILLBOARD_NET_AMT": 5e7,
            "BILLBOARD_BUY_AMT": 8e7,
            "BILLBOARD_SELL_AMT": 3e7,
        },
    ]
    buy_rows = [
        {"SECURITY_CODE": "002467", "EXPLANATION": details[0]["EXPLANATION"], "OPERATEDEPT_NAME": "深股通专用", "BUY": 5e7, "SELL": 1e7, "NET": 4e7},
        {"SECURITY_CODE": "002467", "EXPLANATION": details[0]["EXPLANATION"], "OPERATEDEPT_NAME": "某证券股份有限公司深圳彩田路证券营业部", "BUY": 2e7, "SELL": 0, "NET": 2e7},
    ]
    sell_rows = [
        {"SECURITY_CODE": "002467", "EXPLANATION": details[0]["EXPLANATION"], "OPERATEDEPT_NAME": "机构专用", "BUY": 0, "SELL": 1e8, "NET": -1e8},
    ]
    built = lhb.assemble_day("2026-12-22", details, buy_rows, sell_rows)
    stocks = built["stocks"]
    assert len(stocks) == 2
    assert stocks[0]["code"] == "000001"  # 按净买额排序，净买为正的在前
    assert stocks[1]["code"] == "002467"
    assert stocks[1]["board_count"] == 2
    assert stocks[1]["boards"][0]["name"] == details[0]["EXPLANATION"]  # 买卖总额更大的榜单排前（5.2亿 > 4亿）
    assert stocks[1]["net_amt"] == -1.2e8
    assert stocks[1]["xueqiu"] == "https://xueqiu.com/S/SZ002467"
    board = next(b for b in stocks[1]["boards"] if b["name"] == details[0]["EXPLANATION"])
    assert len(board["buy"]) == 2
    assert board["buy"][0]["name"] == "深股通专用"
    assert board["buy"][1]["name"].endswith("深圳彩田路")
    assert board["sell"][0]["name"] == "机构专用"
    assert built["summary"]["total_stocks"] == 2
    assert built["summary"]["net_buy_count"] == 1
    assert built["summary"]["net_sell_count"] == 1


def test_lhb_get_day_mocked_and_unpublished(app_data, monkeypatch):
    details = [
        {
            "SECURITY_CODE": "000001",
            "SECURITY_NAME_ABBR": "平安银行",
            "CLOSE_PRICE": 12.5,
            "CHANGE_RATE": 10.0,
            "TURNOVERRATE": 8.0,
            "SECUCODE": "000001.SZ",
            "EXPLANATION": "日涨幅偏离值达到7%的前5只证券",
            "EXPLAIN": "",
            "BILLBOARD_NET_AMT": 5e7,
            "BILLBOARD_BUY_AMT": 8e7,
            "BILLBOARD_SELL_AMT": 3e7,
        }
    ]

    def fake_api(report, filter_expr, page_size=500):
        if report == lhb._REPORT_DETAIL:
            if "2026-12-21" in filter_expr:
                return details
            return []
        if report == lhb._REPORT_BUY:
            return [
                {"SECURITY_CODE": "000001", "EXPLANATION": details[0]["EXPLANATION"], "OPERATEDEPT_NAME": "机构专用", "BUY": 1e7, "SELL": 0, "NET": 1e7}
            ]
        return []

    monkeypatch.setattr(lhb, "_api", fake_api)
    now = datetime(2026, 12, 22, 13, 0)
    d = lhb.get_day("2026-12-21", now=now)
    assert d["published"] is True
    assert d["date"] == "2026-12-21"
    assert len(d["stocks"]) == 1
    assert d["stocks"][0]["boards"][0]["buy"][0]["name"] == "机构专用"
    assert not d["notice"]

    # 当日盘中未公布：给出提示与上一可看日期
    d2 = lhb.get_day("2026-12-22", now=now)
    assert d2["published"] is False
    assert d2["prev_available"] == "2026-12-21"
    assert "尚未公布" in d2["notice"]

    with pytest.raises(ValueError):
        lhb.get_day("2026/12/22", now=now)
    with pytest.raises(ValueError):
        lhb.lookup_stock("abc")


def test_lhb_offline_falls_back_to_cache(app_data, monkeypatch):
    def fake_api(report, filter_expr, page_size=500):
        if report == lhb._REPORT_DETAIL and "2026-12-21" in filter_expr:
            return [
                {
                    "SECURITY_CODE": "000001",
                    "SECURITY_NAME_ABBR": "平安银行",
                    "CLOSE_PRICE": 12.5,
                    "CHANGE_RATE": 10.0,
                    "TURNOVERRATE": 8.0,
                    "SECUCODE": "000001.SZ",
                    "EXPLANATION": "日涨幅偏离值达到7%的前5只证券",
                    "EXPLAIN": "",
                    "BILLBOARD_NET_AMT": 5e7,
                    "BILLBOARD_BUY_AMT": 8e7,
                    "BILLBOARD_SELL_AMT": 3e7,
                }
            ]
        return []

    monkeypatch.setattr(lhb, "_api", fake_api)
    now = datetime(2026, 12, 22, 13, 0)
    first = lhb.get_day("2026-12-21", refresh=True, now=now)
    assert first["published"] is True

    def boom(*args, **kwargs):
        raise RuntimeError("network down")

    monkeypatch.setattr(lhb, "_api", boom)
    cached = lhb.get_day("2026-12-21", refresh=True, now=now)
    assert cached["offline"] is True
    assert len(cached["stocks"]) == 1


# ── 自定义策略 ──

def test_custom_builtins_seeded_and_editable(app_data):
    """9 个内置策略写入策略库后，和自定义策略一样支持增删改查、导入导出。"""
    items = custom.list_strategies()
    assert len(items) == 9
    assert all(s.get("builtin") for s in items)
    assert [s["key"] for s in items] == [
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
    assert items[0]["summary"] == "MA5上穿MA20（金叉） 且 量能比（较20日均量） >= 1.5倍"
    # RPS 与定增公告也能用条件积木表达
    assert "120日RPS排名" in items[5]["summary"]
    assert "3倍量" not in items[7]["summary"]
    assert "近5日主力净流入" in items[7]["summary"]
    assert "均线多头排列" in items[7]["summary"]
    assert items[8]["summary"] == "近期有定增公告"

    # 改：直接编辑内置策略条件并保存，id/key 保持不变
    ma = custom.get_strategy("MaVolumeStrategy")
    ma["name"] = "均线放量增强"
    ma["conditions"][1]["value"] = 2
    saved = custom.save_strategy(ma)
    assert saved["id"] == "MaVolumeStrategy"
    assert saved["key"] == "MaVolumeStrategy"
    assert saved["builtin"] is True
    assert saved["name"] == "均线放量增强"
    again = custom.get_strategy("MaVolumeStrategy")
    assert again["name"] == "均线放量增强"
    assert again["conditions"][1]["value"] == 2

    # 导：单个内置策略可导出，导入后作为自定义副本保留
    payload = custom.export_payload("MaVolumeStrategy")
    assert len(payload["strategies"]) == 1
    assert payload["strategies"][0]["name"] == "均线放量增强"
    res = custom.import_strategies(json.dumps(payload, ensure_ascii=False))
    assert res["added"] == 1
    imported = res["items"][0]
    assert imported["builtin"] is False
    assert imported["key"].startswith("custom_")

    # 删：删除内置策略后不会自动重新种入
    assert custom.delete_strategy("TripleVolumeStrategy") is True
    keys = [s["key"] for s in custom.list_strategies()]
    assert "TripleVolumeStrategy" not in keys
    assert len([s for s in keys if not s.startswith("custom_")]) == 8

    # 恢复内置默认：9 个内置策略全部重置，自定义策略保留
    restored = custom.restore_builtins()
    assert restored["restored"] == 9
    labels = [(s["key"], s["name"]) for s in restored["strategies"]]
    assert ("MaVolumeStrategy", "均线放量") in labels
    assert ("TripleVolumeStrategy", "三倍量") in labels
    assert ("VolumeMainForceBullStrategy", "倍量主力多头") in labels
    assert any(k.startswith("custom_") for k, _ in labels)
    # 直接查询导出内容不受外部修改影响
    payload2 = custom.export_payload("TripleVolumeStrategy")
    payload2["strategies"][0]["conditions"].clear()
    assert len(custom.export_payload("TripleVolumeStrategy")["strategies"][0]["conditions"]) == 3


def test_custom_crud_roundtrip(app_data):
    first = custom.list_strategies()
    assert len([s for s in first if s.get("builtin")]) == 9
    assert [s for s in first if not s.get("builtin")] == []
    item = custom.save_strategy(
        {
            "name": "放量突破",
            "description": "站上20日线且放量",
            "logic": "AND",
            "conditions": [
                {"type": "pct_change", "days": 1, "op": ">=", "value": 5},
                {"type": "vol_vs_ma", "period": 20, "op": ">=", "value": 1.5},
                {"type": "bullish", "not": True},
            ],
        }
    )
    assert item["id"]
    assert item["key"] == f"custom_{item['id']}"
    assert item["summary"] == "1日涨跌幅 >= 5% 且 量能比（较20日均量） >= 1.5倍 且 非（今日收阳）"
    custom_only = lambda: [s for s in custom.list_strategies() if not s.get("builtin")]
    assert len(custom_only()) == 1
    assert len(custom.list_strategies()) == 10

    # 名称重复
    with pytest.raises(ValueError, match="已存在"):
        custom.save_strategy({"name": "放量突破", "logic": "AND", "conditions": [{"type": "bullish"}]})
    # 校验错误
    with pytest.raises(ValueError):
        custom.save_strategy({"name": "x", "logic": "AND", "conditions": []})
    with pytest.raises(ValueError):
        custom.save_strategy({"name": "x", "logic": "AND", "conditions": [{"type": "unknown"}]})
    with pytest.raises(ValueError):
        custom.save_strategy({"name": "x", "logic": "AND", "conditions": [{"type": "ma_spread", "short": 20, "long": 10}]})

    # 编辑同一 id
    updated = custom.save_strategy(
        {
            "id": item["id"],
            "name": "放量突破 v2",
            "logic": "OR",
            "conditions": [{"type": "bullish"}],
            "enabled": False,
        }
    )
    assert updated["id"] == item["id"]
    assert updated["summary"] == "今日收阳"
    assert updated["enabled"] is False
    assert len(custom_only()) == 1
    assert [s for s in custom.enabled_strategies() if not s.get("builtin")] == []
    assert len(custom.enabled_strategies()) == 9

    meta = custom.meta_for_key(custom.strategy_key(item["id"]))
    assert meta and meta["label"] == "放量突破 v2"
    assert custom.delete_strategy(item["id"]) is True
    assert custom.delete_strategy(item["id"]) is False
    assert custom_only() == []


def test_custom_import_export(app_data):
    a = custom.save_strategy(
        {"name": "策略A", "logic": "AND", "conditions": [{"type": "pct_change", "days": 1, "op": ">=", "value": 3}]}
    )
    payload = custom.export_payload(a["id"])
    assert payload["kind"] == "custom_strategies"
    assert len(payload["strategies"]) == 1
    assert "id" not in payload["strategies"][0]
    text = json.dumps(payload, ensure_ascii=False)

    res = custom.import_strategies(text)
    assert res["added"] == 1
    assert res["errors"] == []
    names = [s["name"] for s in custom.list_strategies() if not s.get("builtin")]
    assert names == ["策略A", "策略A (导入)"]

    # 直接导入单个策略对象
    res2 = custom.import_strategies({"name": "策略B", "conditions": [{"type": "limit_up"}]})
    assert res2["added"] == 1
    # 全部非法
    with pytest.raises(ValueError):
        custom.import_strategies({"strategies": [{"name": "坏策略", "conditions": [{"type": "nope"}]}]})
    with pytest.raises(ValueError):
        custom.import_strategies("not json")

    all_payload = custom.export_payload("")
    # 9 个内置策略 + 策略A + 导入副本 + 策略B
    assert len(all_payload["strategies"]) == 12


def test_runner_integrates_custom_strategy(app_data, monkeypatch):
    """自定义策略启停、执行、存档与元数据接入选股流程。"""
    import sqlite3

    from sequoia_x.app import runner

    monkeypatch.setattr(paths, "seed_dir", lambda: app_data / "no-seed")
    db = paths.db_path()
    db.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db))
    try:
        conn.execute("CREATE TABLE stock_daily (id INTEGER PRIMARY KEY AUTOINCREMENT, symbol TEXT, date TEXT)")
        conn.execute("INSERT INTO stock_daily (symbol, date) VALUES ('000001', '2026-12-18')")
        conn.commit()
    finally:
        conn.close()

    for builtin in custom.list_strategies():
        if builtin.get("builtin"):
            custom.delete_strategy(builtin["id"])

    item = custom.save_strategy(
        {
            "name": "放量突破",
            "logic": "AND",
            "conditions": [{"type": "pct_change", "days": 1, "op": ">=", "value": 5}],
        }
    )

    called = {}

    def fake_eval(defs, db_path=None):
        called["n"] = len(defs)
        key = custom.strategy_key(defs[0]["id"])
        return {
            "latest_date": "2026-12-18",
            "symbols": 10,
            "load_elapsed": 0.01,
            "results": {key: {"symbols": ["000001"], "elapsed": 0.02}},
        }

    monkeypatch.setattr(custom, "evaluate_strategies", fake_eval)
    detail = runner.run_selection()
    assert called["n"] == 1
    assert detail["data_date"] == "2026-12-18"
    rows = [s for s in detail["strategies"] if s["key"] == item["key"]]
    assert len(rows) == 1
    assert rows[0]["custom"] is True
    assert rows[0]["label"] == "放量突破"
    assert rows[0]["count"] == 1
    assert detail["stocks"][0]["symbol"] == "000001"
    assert item["key"] in detail["stocks"][0]["strategies"]

    metas = runner.strategies_meta()
    assert any(m["key"] == item["key"] and m["label"] == "放量突破" and m["custom"] for m in metas)

    # 停用后不再参与选股
    custom.save_strategy({**item, "enabled": False})
    detail2 = runner.run_selection()
    assert detail2["strategies"] == []


def test_akshare_api_adapter_old_and_new_names():
    """akshare 1.20 起部分接口改名，适配层应同时支持新旧名称。"""
    from sequoia_x.app import updater

    class OldAk:
        def stock_zh_a_daily(self, **kw):
            return ("old_daily", kw["symbol"], kw["adjust"])

        def stock_zh_a_minute(self, **kw):
            return ("old_min", kw["period"])

        def stock_zh_a_spot(self):
            return "old_spot"

        def tool_trade_date_hist_sina(self):
            return "old_cal"

    class NewAk:
        def stock_zh_a_hist_sina(self, **kw):
            return ("new_daily", kw["period"], kw["adjust"])

        def stock_zh_a_hist_min_sina(self, **kw):
            return ("new_min", kw["period"])

        def stock_zh_a_spot_sina(self):
            return "new_spot"

        def calendar_trade_date_hist_sina(self):
            return "new_cal"

    assert updater._ak_history_daily(OldAk(), "sh600000", "20260101", "20260102", "hfq") == (
        "old_daily",
        "sh600000",
        "hfq",
    )
    assert updater._ak_history_daily(NewAk(), "sh600000", "20260101", "20260102", "hfq") == (
        "new_daily",
        "daily",
        "hfq",
    )
    assert updater._ak_minute(OldAk(), "sh600000") == ("old_min", "1")
    assert updater._ak_minute(NewAk(), "sh600000") == ("new_min", "1")
    assert updater._ak_spot(OldAk()) == "old_spot"
    assert updater._ak_spot(NewAk()) == "new_spot"
    assert updater._ak_trade_calendar(OldAk()) == "old_cal"
    assert updater._ak_trade_calendar(NewAk()) == "new_cal"

    with pytest.raises(AttributeError):
        updater._ak_history_daily(object(), "sh600000", "20260101", "20260102", "hfq")
    with pytest.raises(AttributeError):
        updater._ak_spot(object())


def test_custom_rps_and_private_placement_conditions(app_data, monkeypatch):
    """RPS 横截面排名与定增公告事件类条件都能在内置策略中正常求值。"""
    import sqlite3

    from sequoia_x.strategy.private_placement import PrivatePlacementStrategy

    db = app_data / "mkt.db"
    db.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db))
    try:
        conn.execute(
            "CREATE TABLE stock_daily (symbol TEXT, date TEXT, open REAL, high REAL, low REAL, "
            "close REAL, volume REAL, turnover REAL)"
        )
        rows = []
        for i in range(1, 26):
            date = f"2026-01-{i:02d}"
            for symbol, base, drift in (("000001", 10.0, 1.01), ("000002", 10.0, 1.0), ("000003", 10.0, 0.99)):
                close = base * (drift ** i)
                rows.append((symbol, date, close, close * 1.01, close * 0.99, close, 1000.0 + i, 1e7))
        conn.executemany("INSERT INTO stock_daily VALUES (?,?,?,?,?,?,?,?)", rows)
        conn.commit()
    finally:
        conn.close()

    rps_def = custom._normalize(
        {
            "name": "RPS测试",
            "logic": "AND",
            "conditions": [{"type": "rps", "period": 20, "op": ">=", "value": 60}],
        },
        keep_id=False,
    )
    out = custom.evaluate_strategies([rps_def], db_path=str(db))
    assert out["results"][custom.strategy_key(rps_def["id"])]["symbols"] == ["000001", "000002"]

    monkeypatch.setattr(PrivatePlacementStrategy, "run", lambda self: ["000003"])
    pp_def = custom._normalize(
        {"name": "定增测试", "logic": "AND", "conditions": [{"type": "private_placement"}]},
        keep_id=False,
    )
    out2 = custom.evaluate_strategies([pp_def], db_path=str(db))
    assert out2["results"][custom.strategy_key(pp_def["id"])]["symbols"] == ["000003"]


DATABASE = paths.project_root() / "data" / "sequoia_v2.db"


@pytest.mark.skipif(not DATABASE.exists(), reason="缺少种子行情数据库")
def test_custom_evaluate_draft(app_data):
    draft = {
        "name": "试跑",
        "logic": "AND",
        "conditions": [
            {"type": "pct_change", "days": 1, "op": ">=", "value": -100},
            {"type": "close_vs_ma", "period": 20, "op": ">=", "value": -100},
        ],
    }
    res = custom.evaluate_draft(draft, db_path=str(DATABASE))
    assert res["symbols_total"] > 1000
    assert res["count"] == len(res["symbols"])
    assert res["count"] > 0
    assert res["latest_date"]

    # OR 逻辑至少不少于 AND 逻辑
    or_draft = dict(draft, logic="OR")
    res_or = custom.evaluate_draft(or_draft, db_path=str(DATABASE))
    assert res_or["count"] >= res["count"]


# ── 盘中预选 ──

def test_intraday_session_status():
    assert intraday.session_status(datetime(2026, 12, 22, 10, 30))["allowed"] is True
    assert intraday.session_status(datetime(2026, 12, 22, 10, 30))["phase"] == "交易中"
    lunch = intraday.session_status(datetime(2026, 12, 22, 12, 0))
    assert lunch["allowed"] is True and lunch["phase"] == "午间休市"
    assert intraday.session_status(datetime(2026, 12, 22, 9, 20))["allowed"] is False
    assert intraday.session_status(datetime(2026, 12, 22, 15, 1))["allowed"] is False
    assert intraday.session_status(datetime(2026, 12, 26, 10, 30))["allowed"] is False


def test_intraday_run_uses_snapshot_without_writing_db(app_data, monkeypatch):
    import sqlite3

    import pandas as pd

    db = app_data / "sequoia_v2.db"
    db.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db))
    try:
        conn.execute(
            "CREATE TABLE stock_daily (id INTEGER PRIMARY KEY AUTOINCREMENT, symbol TEXT, date TEXT, "
            "open REAL, high REAL, low REAL, close REAL, volume REAL, turnover REAL, UNIQUE(symbol,date))"
        )
        for day in ("2026-12-17", "2026-12-18", "2026-12-21"):
            for sym, close in (("000001", 10.0), ("000002", 10.0)):
                conn.execute(
                    "INSERT INTO stock_daily (symbol,date,open,high,low,close,volume,turnover) VALUES (?,?,?,?,?,?,?,?)",
                    (sym, day, close, close * 1.01, close * 0.99, close, 1000.0, 1e7),
                )
        conn.commit()
    finally:
        conn.close()

    snapshot = pd.DataFrame(
        [
            {"代码": "000001", "名称": "平安银行", "昨收": 10.0, "今开": 10.2, "最高": 11.0, "最低": 10.1,
             "最新价": 11.0, "成交量": 2500.0, "成交额": 2.6e7, "涨跌幅": 10.0},
            {"代码": "000002", "名称": "万科A", "昨收": 10.0, "今开": 10.0, "最高": 10.2, "最低": 9.9,
             "最新价": 10.1, "成交量": 1800.0, "成交额": 1.8e7, "涨跌幅": 1.0},
        ]
    )
    d = custom._normalize(
        {
            "name": "盘中涨5",
            "logic": "AND",
            "conditions": [{"type": "pct_change", "days": 1, "op": ">=", "value": 5}],
        },
        keep_id=False,
    )
    res = intraday.run_intraday(
        now=datetime(2026, 12, 22, 10, 30),
        definitions=[d],
        snapshot=snapshot,
    )
    assert res["trade_date"] == "2026-12-22"
    assert res["data_date"] == "2026-12-21"
    assert res["is_intraday"] is True
    assert res["session"]["allowed"] is True
    assert res["session"]["phase"] == "交易中"
    assert res["session"]["trade_date"] == "2026-12-22"
    assert res["snapshot_sec"] == 0.0
    assert res["unique_count"] == 1
    assert res["stocks"][0]["symbol"] == "000001"
    assert res["stocks"][0]["price"] == 11.0
    assert abs(res["stocks"][0]["change_rate"] - 10.0) < 1e-9
    assert intraday.get_last()["trade_date"] == "2026-12-22"

    # 临时快照不得写入行情库
    conn = sqlite3.connect(str(db))
    try:
        assert conn.execute("SELECT MAX(date) FROM stock_daily").fetchone()[0] == "2026-12-21"
        assert conn.execute("SELECT COUNT(*) FROM stock_daily WHERE date='2026-12-22'").fetchone()[0] == 0
    finally:
        conn.close()

    with pytest.raises(RuntimeError):
        intraday.run_intraday(now=datetime(2026, 12, 22, 15, 30), definitions=[d], snapshot=snapshot)


def test_push_cards_show_only_strategy_name():
    """飞书推送：股票后面只跟策略名称，不再附带策略条件说明。"""
    from sequoia_x.core.config import Settings
    from sequoia_x.notify.feishu import FeishuNotifier

    notifier = FeishuNotifier(
        Settings(db_path="data/test.db", start_date="2024-01-01", feishu_webhook_url="https://example.com/hook")
    )
    results = {"TripleVolumeStrategy": ["000620", "000913"]}
    names = {"000620": "盈新发展", "000913": "钱江摩托"}
    summary = json.dumps(notifier._build_summary_card(results, names), ensure_ascii=False)
    detail = json.dumps(notifier._build_detail_cards(results, names), ensure_ascii=False)
    assert "- 三倍量：2 只" in summary
    assert "量比" not in summary
    assert "000620 盈新发展](https://xueqiu.com/S/SZ000620)：三倍量" in detail
    assert "000913 钱江摩托](https://xueqiu.com/S/SZ000913)：三倍量" in detail
    assert "量比" not in detail and "涨跌幅" not in detail


def test_version_check_compares_and_caches(monkeypatch):
    from sequoia_x.app import version_check

    version_check.reset_cache()
    calls = []

    def fake_fetch(timeout=version_check.TIMEOUT):
        calls.append(1)
        return {
            "tag": "v9.9.0",
            "latest": "9.9.0",
            "url": "https://github.com/czx1999/Strategy/releases/tag/v9.9.0",
            "notes": "## 更新\n* 新功能",
            "published_at": "2026-12-29T00:00:00Z",
            "source": "api",
        }

    monkeypatch.setattr(version_check, "_fetch_remote", fake_fetch)
    res = version_check.check_update("1.2.0")
    assert res["has_update"] is True
    assert res["latest"] == "9.9.0"
    assert res["url"].endswith("/releases/tag/v9.9.0")
    assert "新功能" in res["notes"]
    assert res["cached"] is False
    assert version_check.check_update("1.2.0")["cached"] is True
    assert len(calls) == 1
    assert version_check.check_update("1.2.0", force=True)["cached"] is False
    assert len(calls) == 2
    assert version_check.check_update("9.9.0")["has_update"] is False
    assert version_check.check_update("10.0.0")["ahead"] is True
    assert version_check.parse_version("v1.10.2") == (1, 10, 2)
    assert version_check.parse_version("bad") is None
    version_check.reset_cache()


def test_version_check_offline_degrades(monkeypatch):
    from sequoia_x.app import version_check

    version_check.reset_cache()
    monkeypatch.setattr(
        version_check, "_fetch_remote", lambda timeout=version_check.TIMEOUT: (_ for _ in ()).throw(RuntimeError("offline"))
    )
    res = version_check.check_update("1.2.0")
    assert res["has_update"] is False
    assert res["error"] == "offline"
    assert res["url"] == version_check.RELEASES_URL
    version_check.reset_cache()


def test_external_url_whitelist():
    from sequoia_x.app.server import is_allowed_external_url

    assert is_allowed_external_url("https://xueqiu.com/S/SH600519")
    assert is_allowed_external_url("https://github.com/czx1999/Strategy/releases")
    assert is_allowed_external_url("https://github.com/czx1999/Strategy/releases/tag/v1.3.0")
    assert not is_allowed_external_url("http://github.com/czx1999/Strategy/releases/tag/v1.3.0")
    assert not is_allowed_external_url("https://github.com.evil.com/czx1999/Strategy/releases")
    assert not is_allowed_external_url("https://github.com/evil/Strategy/releases")
    assert not is_allowed_external_url("javascript:alert(1)")
    assert not is_allowed_external_url("https://example.com/")


def test_fast_snapshot_parser_matches_fields():
    """并发快照解析：代码 / 名称 / 价格等字段与数值类型对齐，并过滤非法代码。"""
    from sequoia_x.app import updater

    rows = [
        {
            "symbol": "sh600000", "code": "600000", "name": "浦发银行",
            "trade": "8.560", "pricechange": 0.06, "changepercent": 0.71,
            "buy": "8.55", "sell": "8.56", "settlement": "8.500",
            "open": "8.520", "high": "8.600", "low": "8.500",
            "volume": 123456, "amount": 105000000, "ticktime": "14:59:58",
        },
        {
            "symbol": "bj920000", "code": "920000", "name": "安徽凤凰",
            "trade": "8.920", "pricechange": 0.04, "changepercent": 0.45,
            "buy": "8.920", "sell": "9.020", "settlement": "8.880",
            "open": "8.970", "high": "9.140", "low": "8.910",
            "volume": 426045, "amount": 3838698, "ticktime": "15:30:01",
        },
        {"symbol": "bad", "code": "12", "name": "无效"},
    ]
    df = updater._sina_spot_to_frame(rows)
    assert len(df) == 2
    assert list(df.columns) == [dst for _, dst in updater._SINA_SPOT_FIELDS]
    first = df.iloc[0].to_dict()
    assert first["代码"] == "600000"
    assert first["名称"] == "浦发银行"
    assert first["最新价"] == 8.56
    assert first["昨收"] == 8.5
    assert first["成交量"] == 123456.0
    assert first["成交额"] == 105000000.0
    assert first["时间戳"] == "14:59:58"
    assert df.iloc[1]["代码"] == "920000"


def test_new_strategy_conditions_and_migration(app_data, monkeypatch):
    """倍量主力多头：条件校验、内置模板、资金流数据接入与旧策略库迁移。"""
    from sequoia_x.app import fundflow

    meta = custom.CATALOG_MAP
    assert "main_net_inflow" in meta and "ma_bull_align" in meta
    with pytest.raises(ValueError):
        custom._normalize(
            {"name": "坏多头", "logic": "AND", "conditions": [{"type": "ma_bull_align", "p1": 20, "p2": 10, "p3": 5, "p4": 60}]},
            keep_id=False,
        )

    # 旧版策略库（version=2）：用户删过三倍量；升级后只补新增内置策略，不恢复被删的旧内置
    fresh = custom.list_strategies()
    assert len(fresh) == 9
    path = custom.strategies_path()
    raw = json.loads(path.read_text(encoding="utf-8"))
    raw["version"] = 2
    raw["strategies"] = [s for s in raw["strategies"] if s["id"] not in ("VolumeMainForceBullStrategy", "TripleVolumeStrategy")]
    raw["strategies"].append(
        {"id": "abcd1234", "name": "我的策略", "logic": "AND", "conditions": [{"type": "bullish", "not": False}], "enabled": True}
    )
    path.write_text(json.dumps(raw, ensure_ascii=False), encoding="utf-8")
    migrated = custom.list_strategies()
    keys = [s["key"] for s in migrated]
    assert "VolumeMainForceBullStrategy" in keys
    assert "TripleVolumeStrategy" not in keys
    assert "custom_abcd1234" in keys
    assert json.loads(path.read_text(encoding="utf-8"))["version"] == 3
    # 再次读取不会重复添加
    keys2 = [s["key"] for s in custom.list_strategies()]
    assert keys2.count("VolumeMainForceBullStrategy") == 1


def test_volume_mainforce_bull_strategy_eval(app_data, monkeypatch):
    import sqlite3

    import pandas as pd

    from sequoia_x.app import fundflow

    db = app_data / "sequoia_v2.db"
    db.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db))
    try:
        conn.execute(
            "CREATE TABLE stock_daily (id INTEGER PRIMARY KEY AUTOINCREMENT, symbol TEXT, date TEXT, "
            "open REAL, high REAL, low REAL, close REAL, volume REAL, turnover REAL, UNIQUE(symbol,date))"
        )
        dates = [d.strftime("%Y-%m-%d") for d in pd.bdate_range(end="2026-12-30", periods=70)]
        closes = [10.0 + i * 0.05 for i in range(69)]
        last = closes[-1] * 1.05
        for i, day in enumerate(dates):
            c = last if i == 69 else closes[i]
            vol = 4000.0 if i == 69 else 1000.0
            conn.execute(
                "INSERT INTO stock_daily (symbol,date,open,high,low,close,volume,turnover) VALUES (?,?,?,?,?,?,?,?)",
                ("000001", day, c, c * 1.01, c * 0.99, c, vol, c * vol),
            )
        conn.commit()
    finally:
        conn.close()

    d = custom.get_strategy("VolumeMainForceBullStrategy")
    assert d and d["builtin"] is True
    summary = d["summary"]
    assert "量比（较昨日） >= 3倍" in summary and "近5日主力净流入 > 0亿元" in summary
    assert "均线多头排列（MA5>MA10>MA20>MA60）" in summary

    monkeypatch.setattr(
        fundflow, "fetch_main_net_flow", lambda force=False: {"000001": {"today": 0.1, "d5": 1.25, "d10": 0.3}}
    )
    ok = custom.evaluate_strategies([d], db_path=str(db))
    assert ok["results"]["VolumeMainForceBullStrategy"]["symbols"] == ["000001"]
    assert ok["results"]["VolumeMainForceBullStrategy"]["error"] == ""

    monkeypatch.setattr(
        fundflow, "fetch_main_net_flow", lambda force=False: {"000001": {"today": 0.1, "d5": -0.2, "d10": -0.5}}
    )
    bad = custom.evaluate_strategies([d], db_path=str(db))
    assert bad["results"]["VolumeMainForceBullStrategy"]["symbols"] == []

    def boom(force=False):
        raise RuntimeError("网络不可用")

    monkeypatch.setattr(fundflow, "fetch_main_net_flow", boom)
    err = custom.evaluate_strategies([d], db_path=str(db))
    res = err["results"]["VolumeMainForceBullStrategy"]
    assert res["symbols"] == []
    assert "主力资金数据获取失败" in res["error"]


def test_stock_detail_minute_and_events(app_data, monkeypatch):
    """个股详情：腾讯分时解析 + 本地日 K 拼接 + 统一 B/S 事件（不访问网络）。"""
    import sqlite3

    import pandas as pd

    from sequoia_x.app import stock_detail

    db = app_data / "sequoia_v2.db"
    db.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db))
    try:
        conn.execute(
            "CREATE TABLE stock_daily (id INTEGER PRIMARY KEY AUTOINCREMENT, symbol TEXT, date TEXT, "
            "open REAL, high REAL, low REAL, close REAL, volume REAL, turnover REAL, UNIQUE(symbol,date))"
        )
        dates = [d.strftime("%Y-%m-%d") for d in pd.bdate_range(end="2026-12-29", periods=40)]
        for i, day in enumerate(dates):
            c = 10.0 + i * 0.05
            conn.execute(
                "INSERT INTO stock_daily (symbol,date,open,high,low,close,volume,turnover) VALUES (?,?,?,?,?,?,?,?)",
                ("000001", day, c, c + 0.1, c - 0.1, c, 1000.0, 10000.0),
            )
        conn.commit()
    finally:
        conn.close()

    fake = {
        "symbol": "000001",
        "name": "平安银行",
        "date": "2026-12-30",
        "price": 12.10,
        "prev_close": 12.00,
        "open": 12.01,
        "high": 12.20,
        "low": 11.98,
        "change": 0.10,
        "change_rate": 0.83,
        "volume": 200000.0,
        "amount": 2400000.0,
        "time": "10:30:00",
        "minutes": [
            {"time": "09:30", "index": 0, "price": 12.01, "avg": 12.01, "vol": 50000.0, "cum_vol": 50000.0},
            {"time": "09:31", "index": 1, "price": 12.05, "avg": 12.03, "vol": 50000.0, "cum_vol": 100000.0},
            {"time": "09:32", "index": 2, "price": 12.10, "avg": 12.05, "vol": 50000.0, "cum_vol": 150000.0},
        ],
    }
    monkeypatch.setattr(stock_detail, "_fetch_minute", lambda symbol: fake)
    monkeypatch.setattr(stock_detail, "_CACHE", {})
    res = stock_detail.get_stock_detail("000001", db_path=str(db))
    assert res["symbol"] == "000001" and res["name"] == "平安银行"
    assert res["date"] == "2026-12-30"
    assert res["quote"]["change_rate"] == 0.83
    assert len(res["minutes"]) == 3
    assert len(res["daily"]) == 41 and res["daily"][-1].get("temp") is True
    last = res["daily"][-1]
    # 库内昨收 11.95（40 根最后一根），行情昨收 12.00 → 缩放比 11.95/12.00
    assert abs(last["close"] - 12.10 * 11.95 / 12.00) < 0.02
    assert "mid" in last and "b" in last and "s" in last
    assert isinstance(res["events"], list)
    assert "allowed" in res["session"] and isinstance(res["session"].get("trade_date"), str)

    monkeypatch.setattr(stock_detail, "_stock_names", lambda: {"000001": "平安银行", "000002": "万科A", "000003": "万科企业"})
    assert stock_detail.resolve_symbol("sh000001") == ("000001", [])
    assert stock_detail.resolve_symbol("平安银行") == ("000001", [])
    assert stock_detail.resolve_symbol("万科A") == ("000002", [])
    sym, sug = stock_detail.resolve_symbol("万科")
    assert sym is None and {x["symbol"] for x in sug} == {"000002", "000003"}
    with pytest.raises(stock_detail.StockLookupError):
        stock_detail.resolve_symbol("完全不存在")


def test_fundflow_parsing(monkeypatch):
    from sequoia_x.app import fundflow

    rows = [
        {"f12": "000001", "f14": "平安银行", "f62": 123000000, "f164": -50000000, "f174": 200000000},
        {"f12": "600000", "f14": "浦发银行", "f62": 3000000, "f164": 110000000, "f174": 0},
    ]
    rows += [{"f12": f"{900000 + i:06d}", "f14": "填充", "f62": 0, "f164": 0, "f174": 0} for i in range(98)]
    rows += [{"f12": "301053", "f14": "远信工业", "f62": 0, "f164": 88000000, "f174": None}]
    rows += [{"f12": f"{910000 + i:06d}", "f14": "填充", "f62": 0, "f164": 0, "f174": 0} for i in range(49)]

    def fake_page(pn):
        part = rows[(pn - 1) * 100: pn * 100]
        return pn, part, len(rows)  # 共 150 条 → 2 页

    monkeypatch.setattr(fundflow, "_page", fake_page)
    fundflow.clear_cache()
    monkeypatch.setattr(fundflow, "_CACHE", {"ts": 0.0, "data": {}})
    data = fundflow.fetch_main_net_flow(force=True)
    assert len(data) == 150
    assert data["000001"] == {"name": "平安银行", "today": 1.23, "d5": -0.5, "d10": 2.0}
    assert data["600000"]["d5"] == 1.1
    assert data["301053"]["d10"] is None
    # 缓存命中：不再调用 _page
    monkeypatch.setattr(fundflow, "_page", lambda pn: (_ for _ in ()).throw(AssertionError("应使用缓存")))
    assert fundflow.main_net_inflow_5d("600000") == 1.1
    fundflow.clear_cache()


def test_risk_banner_present():
    """主区域顶部常驻风险提示横幅：文案与位置。"""
    html = (Path(__file__).resolve().parents[1] / "sequoia_x" / "app" / "web" / "index.html").read_text(encoding="utf-8")
    main_at = html.index('<div class="main">')
    banner_at = html.index('class="risk-banner"')
    topbar_at = html.index('<header class="topbar">')
    assert main_at < banner_at < topbar_at
    assert "炒股的精髓就4个字：尽早离去" in html
    assert "股市有风险，投资需谨慎" in html
    assert "不构成任何投资建议" in html
    css = (Path(__file__).resolve().parents[1] / "sequoia_x" / "app" / "web" / "style.css").read_text(encoding="utf-8")
    assert ".risk-banner" in css and ".risk-main" in css


def test_minute_kline_parse_and_bs(monkeypatch):
    """分钟 K 线：解析、公式①与统一四公式的 B/S 标注、非法周期回退。"""
    import numpy as np

    from sequoia_x.app import bs_points, stock_detail

    parsed = stock_detail._parse_mkline_rows(
        [
            ["202612311435", "11.11", "11.09", "11.11", "11.07", "5049.00", {}, "17.71"],
            ["bad", "1", "1", "1", "1", "1"],
            ["202612311430", "11.12", "11.11", "11.13", "11.10", "3694.00", {}, "12.96"],
        ]
    )
    assert len(parsed) == 2
    assert parsed[0]["label"] == "12-31 14:35" and parsed[0]["date"] == "2026-12-31"
    assert parsed[0]["open"] == 11.11 and parsed[0]["close"] == 11.09
    assert parsed[0]["high"] == 11.11 and parsed[0]["low"] == 11.07
    assert parsed[0]["volume"] == 504900.0

    rng = np.random.default_rng(3)
    closes = np.round(10 + np.cumsum(rng.normal(0, 0.08, 140)), 3)
    bars = []
    for i, c in enumerate(closes):
        o = float(closes[i - 1] if i else c)
        bars.append(
            {
                "date": "2026-12-31",
                "hhmm": f"{9 + i // 60:02d}:{i % 60:02d}",
                "label": f"12-31 {9 + i // 60:02d}:{i % 60:02d}",
                "open": o,
                "close": float(c),
                "high": float(max(o, c) + 0.02),
                "low": float(min(o, c) - 0.02),
                "volume": 100000.0 + i,
            }
        )
    monkeypatch.setattr(stock_detail, "_fetch_minute_kline", lambda symbol, period, count=320: bars)
    monkeypatch.setattr(stock_detail, "_stock_names", lambda: {"002735": "王子新材"})
    stock_detail.clear_kline_cache()
    series = bs_points.evaluate_series(closes, [b["volume"] for b in bars])

    tdx = stock_detail.get_kline_detail("002735", period="m5", algo="tdx")
    assert tdx["symbol"] == "002735" and tdx["name"] == "王子新材"
    assert tdx["period"] == "m5" and tdx["algo"] == "tdx" and tdx["count"] == len(bars)
    assert [b["b"] for b in tdx["bars"]] == [bool(x) for x in series["cross_bw"]]
    assert [b["s"] for b in tdx["bars"]] == [bool(x) for x in series["s1"]]
    assert tdx["bs_b_count"] == int(series["cross_bw"].sum())
    assert tdx["bs_s_count"] == int(series["s1"].sum())
    assert all("BOLLB" in b["b_reason"] for b in tdx["bars"] if b["b"])
    assert "mid" in tdx["bars"][-1] and "top" in tdx["bars"][-1] and "bottom" in tdx["bars"][-1]

    unified = stock_detail.get_kline_detail("002735", period="m15x", algo="unified")
    assert unified["period"] == "m5" and unified["algo"] == "unified"
    assert [b["b"] for b in unified["bars"]] == [bool(x) for x in series["unified_b"]]
    assert [b["s"] for b in unified["bars"]] == [bool(x) for x in series["unified_s"]]

    with pytest.raises(stock_detail.StockLookupError):
        stock_detail.get_kline_detail("完全不存在", period="m5")
