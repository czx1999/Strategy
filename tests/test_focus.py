"""重点监控（多只重点股）测试：假行情 / 假飞书，不访问网络。"""

from __future__ import annotations

import json
from datetime import datetime

import pytest

from sequoia_x.app import focus, stock_detail


def _ts(text: str) -> float:
    return datetime.strptime(text, "%Y-%m-%d %H:%M:%S").timestamp()


NAMES = {
    "301053": "远信工业",
    "688489": "三未信安",
    "000002": "万科A",
    "000003": "万科企业",
    "600000": "浦发银行",
}


@pytest.fixture()
def env(tmp_path, monkeypatch):
    data_dir = tmp_path / "appdata"
    monkeypatch.setenv("SEQUOIA_APP_DATA", str(data_dir))
    clock = {"ts": _ts("2026-12-30 14:00:00")}
    state_box = {
        "details": {},
        "errors": {},
        "posts": [],
        "webhook": "https://open.feishu.cn/open-apis/bot/v2/hook/test",
        "resp_code": 0,
    }

    monkeypatch.setattr(focus, "_now_ts", lambda: clock["ts"])
    monkeypatch.setattr(focus.stock_detail, "_stock_names", lambda: NAMES)
    monkeypatch.setattr(
        focus.intraday, "session_status", lambda now=None: {"allowed": True, "phase": "交易中", "message": "交易时段"}
    )
    monkeypatch.setattr(focus.state, "load_config", lambda: {"webhook": state_box["webhook"], "auto_push": True})

    def fake_detail(symbol):
        if symbol in state_box["errors"]:
            raise state_box["errors"][symbol]
        detail = state_box["details"].get(symbol)
        if detail is None:
            raise RuntimeError(f"未找到股票 {symbol} 的实时行情")
        return detail

    monkeypatch.setattr(focus.stock_detail, "get_stock_detail", fake_detail)

    class FakeResp:
        status_code = 200

        def json(self):
            return {"code": state_box["resp_code"], "msg": "ok"}

    def fake_post(url, json=None, timeout=None):
        state_box["posts"].append({"url": url, "json": json, "timeout": timeout})
        return FakeResp()

    monkeypatch.setattr(focus.requests, "post", fake_post)
    focus.reset_monitor()

    def ev(time, typ, price=28.0, reason="测试原因"):
        return {"time": time, "index": 0, "price": price, "type": typ, "reason": reason, "rules": [reason]}

    def set_events(symbol, events, day="2026-12-30", name=None, price=28.46, chg=3.12):
        state_box["details"][symbol] = {
            "symbol": symbol,
            "name": name or NAMES.get(symbol, symbol),
            "date": day,
            "quote": {"price": price, "change_rate": chg},
            "events": events,
            "session": {"allowed": True, "phase": "交易中", "message": "交易时段"},
        }

    yield {"clock": clock, "state": state_box, "set_events": set_events, "ev": ev, "data_dir": data_dir}
    focus.reset_monitor()


def test_settings_migration_and_multi_watchlist(env, monkeypatch):
    cfg = focus.load_settings()
    assert cfg == {"symbols": [], "selected": "", "sound": True, "feishu": False}

    pub = focus.set_focus("远信工业")
    assert [x["symbol"] for x in pub["symbols"]] == ["301053"] and pub["selected"] == "301053"
    assert pub["symbols"][0]["name"] == "远信工业"
    assert pub["sound"] is True and pub["feishu"] is False and pub["webhook_configured"] is True
    assert (env["data_dir"] / "focus.json").exists()

    pub2 = focus.set_focus("688489")
    assert [x["symbol"] for x in pub2["symbols"]] == ["301053", "688489"] and pub2["selected"] == "688489"
    pub3 = focus.set_focus("301053")
    assert [x["symbol"] for x in pub3["symbols"]] == ["301053", "688489"] and pub3["selected"] == "301053"

    r = focus.update_settings(select="688489", sound=False, feishu=True)
    assert r["settings"]["selected"] == "688489" and r["settings"]["sound"] is False and r["settings"]["feishu"] is True
    saved = json.loads((env["data_dir"] / "focus.json").read_text(encoding="utf-8"))
    assert [x["symbol"] for x in saved["symbols"]] == ["301053", "688489"]

    # 移除选中的股票，自动选中剩余第一只
    r2 = focus.update_settings(remove="688489")
    assert r2["removed"] == "688489" and [x["symbol"] for x in r2["settings"]["symbols"]] == ["301053"]
    assert r2["settings"]["selected"] == "301053"

    # 上限 10 只：临时把上限调小验证
    monkeypatch.setattr(focus, "MAX_WATCH", 2)
    focus.set_focus("000002")
    with pytest.raises(ValueError) as e_lim:
        focus.set_focus("600000")
    assert "最多同时监控 2 只" in str(e_lim.value)
    monkeypatch.setattr(focus, "MAX_WATCH", 10)

    with pytest.raises(stock_detail.StockLookupError) as e1:
        focus.set_focus("万科")
    assert {x["symbol"] for x in (e1.value.suggestions or [])} == {"000002", "000003"}
    with pytest.raises(stock_detail.StockLookupError):
        focus.set_focus("完全不存在")

    r3 = focus.update_settings(clear=True)
    assert r3["cleared"] is True and r3["settings"]["symbols"] == [] and r3["settings"]["selected"] == ""
    assert focus.boot()["settings"]["symbols"] == []


def test_legacy_single_symbol_file_migrates(env):
    path = env["data_dir"] / "focus.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps({"symbol": "301053", "name": "远信工业", "sound": False, "feishu": True}),
        encoding="utf-8",
    )
    cfg = focus.load_settings()
    assert cfg["symbols"] == [{"symbol": "301053", "name": "远信工业"}]
    assert cfg["selected"] == "301053" and cfg["sound"] is False and cfg["feishu"] is True
    pub = focus._public(cfg)
    assert pub["symbols"] == [{"symbol": "301053", "name": "远信工业"}] and pub["selected"] == "301053"


def test_multi_refresh_baseline_and_new_events(env):
    assert focus.refresh()["ok"] is False and focus.refresh()["code"] == "no_symbol"
    ev, set_events = env["ev"], env["set_events"]
    focus.set_focus("301053")
    focus.set_focus("688489")
    set_events("301053", [ev("09:45", "B", 27.13)])
    set_events("688489", [])

    r1 = focus.refresh()
    assert r1["ok"] is True and [s["symbol"] for s in r1["stocks"]] == ["301053", "688489"]
    assert all(s["baseline"] == "first" and s["new_events"] == [] for s in r1["stocks"])
    assert r1["new_events"] == []

    # 第二只出现新信号，只报第二只
    env["clock"]["ts"] += 10
    set_events("688489", [ev("10:18", "B", 40.05, "④ BUY1 收复下轨+MACD红柱放大")])
    r2 = focus.refresh()
    assert r2["new_events"] == [
        {
            "symbol": "688489",
            "name": "三未信安",
            "date": "2026-12-30",
            "event": ev("10:18", "B", 40.05, "④ BUY1 收复下轨+MACD红柱放大"),
        }
    ]
    assert [s["baseline"] for s in r2["stocks"]] == ["ok", "ok"]

    # 两只同一轮都出现新信号：按列表顺序合并返回
    env["clock"]["ts"] += 10
    set_events("301053", [ev("09:45", "B", 27.13), ev("10:32", "S", 28.05, "④ SELL1 跌破上轨")])
    set_events("688489", [ev("10:18", "B", 40.05), ev("10:40", "S", 41.2, "④ SELL2 跌破中轨MA20")])
    r3 = focus.refresh()
    assert [(x["symbol"], x["event"]["type"], x["event"]["time"]) for x in r3["new_events"]] == [
        ("301053", "S", "10:32"),
        ("688489", "S", "10:40"),
    ]
    assert focus.refresh()["new_events"] == []


def test_add_stock_does_not_reset_existing_and_resets_are_per_stock(env):
    ev, set_events = env["ev"], env["set_events"]
    focus.set_focus("301053")
    set_events("301053", [ev("09:45", "B")])
    focus.refresh()
    env["clock"]["ts"] += 10

    # 新增第二只：第二只建立基线，第一只照常检测新事件
    focus.set_focus("688489")
    set_events("301053", [ev("09:45", "B"), ev("10:32", "S")])
    set_events("688489", [ev("10:20", "S", 41.0)])
    r = focus.refresh()
    by_sym = {s["symbol"]: s for s in r["stocks"]}
    assert by_sym["688489"]["baseline"] == "first" and by_sym["688489"]["new_events"] == []
    assert [(x["symbol"], x["event"]["time"]) for x in r["new_events"]] == [("301053", "10:32")]

    # 跨交易日：全部重新建立基线
    env["clock"]["ts"] += 10
    set_events("301053", [ev("09:31", "B")], day="2026-12-31")
    set_events("688489", [ev("09:33", "S", 40.0)], day="2026-12-31")
    r2 = focus.refresh()
    assert all(s["baseline"] == "new_day" for s in r2["stocks"]) and r2["new_events"] == []

    # 间隔超过 5 分钟：重建基线不补记
    env["clock"]["ts"] += 301
    set_events("301053", [ev("09:31", "B"), ev("10:01", "S")], day="2026-12-31")
    set_events("688489", [ev("09:33", "S", 40.0), ev("10:02", "B", 40.5)], day="2026-12-31")
    r3 = focus.refresh()
    assert all(s["baseline"] == "reset" for s in r3["stocks"]) and r3["new_events"] == []


def test_partial_fetch_failure_does_not_block_other_stocks(env):
    ev, set_events = env["ev"], env["set_events"]
    focus.set_focus("301053")
    focus.set_focus("688489")
    set_events("301053", [])
    set_events("688489", [])
    focus.refresh()

    env["clock"]["ts"] += 10
    set_events("301053", [ev("10:32", "S", 28.05)])
    env["state"]["errors"]["688489"] = RuntimeError("实时行情获取失败：网络异常")
    r = focus.refresh()
    assert r["ok"] is True
    by_sym = {s["symbol"]: s for s in r["stocks"]}
    assert by_sym["688489"]["ok"] is False and "网络异常" in by_sym["688489"]["error"]
    assert by_sym["301053"]["ok"] is True
    assert [(x["symbol"], x["event"]["time"]) for x in r["new_events"]] == [("301053", "10:32")]

    # 恢复后仍能正常检测新事件
    env["state"]["errors"].pop("688489")
    env["clock"]["ts"] += 10
    set_events("688489", [ev("10:45", "B", 40.5)])
    r2 = focus.refresh()
    assert [(x["symbol"], x["event"]["type"], x["event"]["time"]) for x in r2["new_events"]] == [("688489", "B", "10:45")]

    # 全部失败：ok=False 但每只股票仍带各自错误
    env["state"]["errors"]["301053"] = RuntimeError("实时行情获取失败：网络异常")
    env["state"]["errors"]["688489"] = RuntimeError("实时行情获取失败：网络异常")
    env["clock"]["ts"] += 10
    r3 = focus.refresh()
    assert r3["ok"] is False and r3["code"] == "fetch_failed"
    assert len(r3["stocks"]) == 2 and all(s["ok"] is False for s in r3["stocks"])


def test_feishu_push_multiple_stocks_only_new_events(env):
    ev, set_events = env["ev"], env["set_events"]
    focus.set_focus("301053")
    focus.set_focus("688489")
    focus.update_settings(feishu=True, sound=True)
    set_events("301053", [])
    set_events("688489", [])
    r1 = focus.refresh()
    assert r1["feishu"] == {"sent": 0, "error": ""} and env["state"]["posts"] == []

    env["clock"]["ts"] += 10
    set_events("301053", [ev("10:32", "S", 28.05, "④ SELL1 跌破上轨")])
    set_events("688489", [ev("10:40", "B", 40.05, "④ BUY1 收复下轨")])
    r2 = focus.refresh()
    assert r2["feishu"] == {"sent": 2, "error": ""}
    assert len(env["state"]["posts"]) == 2
    titles = [p["json"]["card"]["header"]["title"]["content"] for p in env["state"]["posts"]]
    assert any("卖点 S" in t and "远信工业" in t and "301053" in t for t in titles)
    assert any("买点 B" in t and "三未信安" in t and "688489" in t for t in titles)
    bodies = [p["json"]["card"]["elements"][0]["text"]["content"] for p in env["state"]["posts"]]
    assert any("28.05" in b and "④ SELL1 跌破上轨" in b for b in bodies)
    assert any("40.05" in b and "④ BUY1 收复下轨" in b for b in bodies)
    temps = [p["json"]["card"]["header"]["template"] for p in env["state"]["posts"]]
    assert sorted(temps) == ["green", "red"]

    env["clock"]["ts"] += 10
    r3 = focus.refresh()
    assert r3["new_events"] == [] and len(env["state"]["posts"]) == 2

    focus.update_settings(feishu=False)
    env["clock"]["ts"] += 10
    set_events("301053", [ev("10:32", "S", 28.05), ev("13:12", "B", 27.62)])
    r4 = focus.refresh()
    assert len(r4["new_events"]) == 1 and len(env["state"]["posts"]) == 2


def test_feishu_errors_and_all_fetch_error(env):
    ev, set_events = env["ev"], env["set_events"]
    focus.set_focus("301053")
    focus.update_settings(feishu=True)
    env["state"]["webhook"] = ""
    set_events("301053", [ev("09:45", "B")])
    focus.refresh()
    env["clock"]["ts"] += 10
    set_events("301053", [ev("09:45", "B"), ev("10:32", "S")])
    r = focus.refresh()
    assert r["ok"] is True and r["feishu"]["sent"] == 0 and "尚未配置飞书 Webhook" in r["feishu"]["error"]
    assert r["stocks"][0]["feishu_error"] == r["feishu"]["error"]

    env["state"]["webhook"] = "https://open.feishu.cn/open-apis/bot/v2/hook/test"
    env["state"]["resp_code"] = 19021
    env["clock"]["ts"] += 10
    set_events("301053", [ev("09:45", "B"), ev("10:32", "S"), ev("13:12", "B", 27.62)])
    r2 = focus.refresh()
    assert r2["feishu"]["sent"] == 0 and "飞书推送失败" in r2["feishu"]["error"]

    # 行情异常：单只失败
    focus.update_settings(feishu=False)
    env["state"]["errors"]["301053"] = RuntimeError("实时行情获取失败：网络异常")
    env["clock"]["ts"] += 10
    r3 = focus.refresh()
    assert r3["ok"] is False and "实时行情获取失败" in r3["error"]
    assert r3["stocks"][0]["detail"] is None and r3["new_events"] == []

    # 恢复后仍能正常检测
    env["state"]["errors"].pop("301053")
    env["clock"]["ts"] += 10
    set_events("301053", [ev("09:45", "B"), ev("10:32", "S"), ev("13:12", "B"), ev("14:05", "S", 28.3)])
    r4 = focus.refresh()
    assert r4["ok"] is True and [(x["event"]["type"], x["event"]["time"]) for x in r4["new_events"]] == [("S", "14:05")]
