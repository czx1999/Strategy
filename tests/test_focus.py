"""重点监控模块测试（假行情 / 假飞书，不访问网络）。"""

from __future__ import annotations

from datetime import datetime

import pytest

from sequoia_x.app import focus, stock_detail


def _ts(text: str) -> float:
    return datetime.strptime(text, "%Y-%m-%d %H:%M:%S").timestamp()


@pytest.fixture()
def env(tmp_path, monkeypatch):
    data_dir = tmp_path / "appdata"
    monkeypatch.setenv("SEQUOIA_APP_DATA", str(data_dir))
    clock = {"ts": _ts("2026-12-30 14:00:00")}
    state_box = {"detail": None, "error": None, "posts": [], "webhook": "https://open.feishu.cn/open-apis/bot/v2/hook/test", "resp_code": 0}
    names = {"301053": "远信工业", "688489": "三未信安", "000002": "万科A", "000003": "万科企业"}

    monkeypatch.setattr(focus, "_now_ts", lambda: clock["ts"])
    monkeypatch.setattr(focus.stock_detail, "_stock_names", lambda: names)
    monkeypatch.setattr(focus.intraday, "session_status", lambda now=None: {"allowed": True, "phase": "交易中", "message": "交易时段"})
    monkeypatch.setattr(focus.state, "load_config", lambda: {"webhook": state_box["webhook"], "auto_push": True})

    def fake_detail(symbol):
        if state_box["error"]:
            raise state_box["error"]
        return state_box["detail"]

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

    def set_events(events, day="2026-12-30", symbol="301053", name="远信工业"):
        state_box["detail"] = {
            "symbol": symbol,
            "name": name,
            "date": day,
            "quote": {"price": 28.46, "change_rate": 3.12},
            "events": events,
            "session": {"allowed": True, "phase": "交易中", "message": "交易时段"},
        }

    def ev(time, typ, price=28.0, reason="测试原因"):
        return {"time": time, "index": 0, "price": price, "type": typ, "reason": reason, "rules": [reason]}

    yield {"clock": clock, "state": state_box, "set_events": set_events, "ev": ev, "data_dir": data_dir}
    focus.reset_monitor()


def test_settings_and_set_focus(env):
    cfg = focus.load_settings()
    assert cfg == {"symbol": "", "name": "", "sound": True, "feishu": False}
    pub = focus.set_focus("远信工业")
    assert pub["symbol"] == "301053" and pub["name"] == "远信工业"
    assert pub["sound"] is True and pub["feishu"] is False and pub["webhook_configured"] is True
    saved = focus.load_settings()
    assert saved["symbol"] == "301053"
    assert (env["data_dir"] / "focus.json").exists()

    res = focus.set_focus("688489")
    assert res["symbol"] == "688489" and res["name"] == "三未信安"
    r = focus.update_settings(sound=False, feishu=True)
    assert r["settings"]["sound"] is False and r["settings"]["feishu"] is True
    assert focus.load_settings()["feishu"] is True

    with pytest.raises(stock_detail.StockLookupError) as e1:
        focus.set_focus("万科")
    assert {x["symbol"] for x in (e1.value.suggestions or [])} == {"000002", "000003"}
    with pytest.raises(stock_detail.StockLookupError):
        focus.set_focus("完全不存在")

    r2 = focus.update_settings(clear=True)
    assert r2["cleared"] is True and r2["settings"]["symbol"] == ""
    assert focus.load_settings()["symbol"] == ""

    boot = focus.boot()
    assert boot["ok"] is True and boot["settings"]["symbol"] == "" and boot["session"]["allowed"] is True


def test_refresh_baseline_and_new_events(env):
    assert focus.refresh()["ok"] is False
    assert focus.refresh()["code"] == "no_symbol"
    focus.set_focus("301053")

    ev = env["ev"]
    env["set_events"]([ev("09:45", "B", 27.13)])
    r1 = focus.refresh()
    assert r1["ok"] is True and r1["baseline"] == "first"
    assert r1["new_events"] == [] and r1["detail"]["events"][0]["time"] == "09:45"
    assert r1["settings"]["name"] == "远信工业"

    env["clock"]["ts"] += 10
    r2 = focus.refresh()
    assert r2["baseline"] == "ok" and r2["new_events"] == []

    env["clock"]["ts"] += 10
    env["set_events"]([ev("09:45", "B", 27.13), ev("10:32", "S", 28.05, "④ SELL1 跌破上轨")])
    r3 = focus.refresh()
    assert r3["baseline"] == "ok"
    assert [(e["type"], e["time"]) for e in r3["new_events"]] == [("S", "10:32")]
    assert r3["new_events"][0]["reason"] == "④ SELL1 跌破上轨"

    # 重复刷新不重复报
    r4 = focus.refresh()
    assert r4["new_events"] == []
    # 同一分钟再出现 B 也记为新事件
    env["set_events"]([ev("09:45", "B", 27.13), ev("10:32", "S", 28.05), ev("13:12", "B", 27.62)])
    env["clock"]["ts"] += 10
    assert [e["time"] for e in focus.refresh()["new_events"]] == ["13:12"]


def test_refresh_resets_on_new_day_long_gap_and_switch(env):
    ev = env["ev"]
    focus.set_focus("301053")
    env["set_events"]([ev("09:45", "B")])
    focus.refresh()
    env["clock"]["ts"] += 10
    env["set_events"]([ev("09:45", "B"), ev("10:32", "S")])
    assert len(focus.refresh()["new_events"]) == 1

    # 间隔超过 5 分钟：重建基线，不补记期间事件
    env["clock"]["ts"] += 301
    env["set_events"]([ev("09:45", "B"), ev("10:32", "S"), ev("13:12", "B", 27.62)])
    r = focus.refresh()
    assert r["baseline"] == "reset" and r["new_events"] == []

    # 跨交易日：重建基线
    env["clock"]["ts"] += 10
    env["set_events"]([ev("09:31", "B")], day="2026-12-31")
    r2 = focus.refresh()
    assert r2["baseline"] == "new_day" and r2["new_events"] == []

    # 换股：重建基线
    focus.set_focus("688489")
    env["set_events"]([ev("09:45", "B")], symbol="688489", name="三未信安")
    r3 = focus.refresh()
    assert r3["baseline"] == "first" and r3["new_events"] == []
    assert r3["detail"]["symbol"] == "688489"


def test_feishu_push_only_new_events(env):
    ev = env["ev"]
    focus.set_focus("301053")
    focus.update_settings(feishu=True, sound=True)
    env["set_events"]([ev("09:45", "B", 27.13)])
    r1 = focus.refresh()
    assert r1["feishu"] == {"sent": 0, "error": ""} and env["state"]["posts"] == []

    env["clock"]["ts"] += 10
    env["set_events"]([ev("09:45", "B", 27.13), ev("10:32", "S", 28.05, "④ SELL1 跌破上轨")])
    r2 = focus.refresh()
    assert r2["feishu"]["sent"] == 1
    assert len(env["state"]["posts"]) == 1
    payload = env["state"]["posts"][0]["json"]
    assert payload["msg_type"] == "interactive"
    title = payload["card"]["header"]["title"]["content"]
    body = payload["card"]["elements"][0]["text"]["content"]
    assert "卖点 S" in title and "远信工业" in title and "301053" in title
    assert "28.05" in body and "④ SELL1 跌破上轨" in body
    assert payload["card"]["header"]["template"] == "green"
    assert env["state"]["posts"][0]["url"].startswith("https://open.feishu.cn/")

    env["clock"]["ts"] += 10
    r3 = focus.refresh()
    assert r3["new_events"] == [] and len(env["state"]["posts"]) == 1

    # 关闭开关后不再推
    focus.update_settings(feishu=False)
    env["set_events"]([ev("09:45", "B"), ev("10:32", "S"), ev("13:12", "B", 27.62)])
    env["clock"]["ts"] += 10
    r4 = focus.refresh()
    assert len(r4["new_events"]) == 1 and len(env["state"]["posts"]) == 1


def test_feishu_errors_and_fetch_error(env):
    ev = env["ev"]
    focus.set_focus("301053")
    focus.update_settings(feishu=True)
    env["state"]["webhook"] = ""
    env["set_events"]([ev("09:45", "B")])
    focus.refresh()
    env["clock"]["ts"] += 10
    env["set_events"]([ev("09:45", "B"), ev("10:32", "S")])
    r = focus.refresh()
    assert r["ok"] is True and r["feishu"]["sent"] == 0 and "尚未配置飞书 Webhook" in r["feishu"]["error"]

    env["state"]["webhook"] = "https://open.feishu.cn/open-apis/bot/v2/hook/test"
    env["state"]["resp_code"] = 19021
    env["clock"]["ts"] += 10
    env["set_events"]([ev("09:45", "B"), ev("10:32", "S"), ev("13:12", "B", 27.62)])
    r2 = focus.refresh()
    assert r2["feishu"]["sent"] == 0 and "飞书推送失败" in r2["feishu"]["error"]

    # 行情异常返回 ok=False，不抛异常
    focus.update_settings(feishu=False)
    env["state"]["error"] = RuntimeError("实时行情获取失败：网络异常")
    env["clock"]["ts"] += 10
    r3 = focus.refresh()
    assert r3["ok"] is False and "实时行情获取失败" in r3["error"]
    assert r3["detail"] is None and r3["new_events"] == []

    # 恢复后仍能正常检测
    env["state"]["error"] = None
    env["clock"]["ts"] += 10
    env["set_events"]([ev("09:45", "B"), ev("10:32", "S"), ev("13:12", "B"), ev("14:05", "S", 28.3)])
    r4 = focus.refresh()
    assert r4["ok"] is True and [(e["type"], e["time"]) for e in r4["new_events"]] == [("S", "14:05")]
