"""龙虎榜与自定义策略（条件积木）单元测试。"""

from __future__ import annotations

import json
from datetime import datetime

import pytest

from sequoia_x.app import custom, lhb, paths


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

def test_custom_builtin_templates():
    items = custom.builtin_templates()
    assert len(items) == 8
    by_key = {b["key"]: b for b in items}
    assert by_key["MaVolumeStrategy"]["copyable"] is True
    assert by_key["MaVolumeStrategy"]["summary"] == "MA5上穿MA20（金叉） 且 量能比（较20日均量） >= 1.5倍"
    for b in items:
        if b["copyable"]:
            assert b["template"] and b["summary"]
            normalized = custom._normalize({"name": f"{b['label']}（自定义）", **b["template"]})
            assert normalized["conditions"]
        else:
            assert b["template"] is None and b["note"]
    assert by_key["RpsBreakoutStrategy"]["copyable"] is False
    assert by_key["PrivatePlacementStrategy"]["copyable"] is False
    # 修改模板不能影响下一次返回
    tpl = by_key["TripleVolumeStrategy"]["template"]
    tpl["conditions"].clear()
    assert custom.builtin_templates()[6]["template"]["conditions"]


def test_custom_crud_roundtrip(app_data):
    assert custom.list_strategies() == []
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
    assert len(custom.list_strategies()) == 1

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
    assert len(custom.list_strategies()) == 1
    assert custom.enabled_strategies() == []

    meta = custom.meta_for_key(custom.strategy_key(item["id"]))
    assert meta and meta["label"] == "放量突破 v2"
    assert custom.delete_strategy(item["id"]) is True
    assert custom.delete_strategy(item["id"]) is False
    assert custom.list_strategies() == []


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
    names = [s["name"] for s in custom.list_strategies()]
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
    assert len(all_payload["strategies"]) == 3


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

    item = custom.save_strategy(
        {
            "name": "放量突破",
            "logic": "AND",
            "conditions": [{"type": "pct_change", "days": 1, "op": ">=", "value": 5}],
        }
    )
    monkeypatch.setattr(runner, "STRATEGY_ORDER", [])
    monkeypatch.setattr(runner, "STRATEGY_CLASSES", {})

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
