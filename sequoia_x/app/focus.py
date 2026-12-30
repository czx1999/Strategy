"""重点监控：盯住单只股票的实时 B/S 买点 / 卖点，新触发时返回给前端提醒并按开关推飞书。

- 配置（股票代码/名称、提示音、飞书推送）保存在数据目录 focus.json；
- 每次 refresh() 复用 stock_detail 的实时分时 / 报价 / 统一 B/S 事件，与上一轮已见事件比较，
  只把新增事件当作新触发；
- 首次刷新、换股、跨交易日或间隔超过 5 分钟只建立基线，不把历史事件当新提醒；
- 飞书推送复用 config.json 里已配置的 Webhook（与选股推送同一机器人），失败只返回说明不抛异常。
"""

from __future__ import annotations

import json
import threading
import time
from datetime import datetime
from typing import Any

import requests

from sequoia_x.app import intraday, paths, state, stock_detail

_DEFAULT_SETTINGS: dict[str, Any] = {"symbol": "", "name": "", "sound": True, "feishu": False}
_BASELINE_GAP_SEC = 300.0
_REFRESH_LOCK = threading.Lock()
_LOCK = threading.Lock()
_MON: dict[str, Any] = {"symbol": "", "day": "", "keys": set(), "ts": 0.0}


def _now_ts() -> float:
    return time.time()


def reset_monitor() -> None:
    """清空本轮已见事件基线（换股 / 取消重点监控 / 测试用）。"""
    with _LOCK:
        _MON.update({"symbol": "", "day": "", "keys": set(), "ts": 0.0})


# ── 配置读写 ──

def _focus_path():
    return paths.data_dir() / "focus.json"


def load_settings() -> dict[str, Any]:
    cfg = dict(_DEFAULT_SETTINGS)
    path = _focus_path()
    if path.exists():
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except Exception:  # noqa: BLE001
            data = {}
        if isinstance(data, dict):
            sym = str(data.get("symbol") or "").strip()
            cfg["symbol"] = sym if sym.isdigit() and len(sym) == 6 else ""
            cfg["name"] = str(data.get("name") or "").strip() if cfg["symbol"] else ""
            if "sound" in data:
                cfg["sound"] = bool(data["sound"])
            if "feishu" in data:
                cfg["feishu"] = bool(data["feishu"])
    return cfg


def save_settings(cfg: dict[str, Any]) -> None:
    path = _focus_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "symbol": str(cfg.get("symbol") or ""),
        "name": str(cfg.get("name") or ""),
        "sound": bool(cfg.get("sound", True)),
        "feishu": bool(cfg.get("feishu", False)),
        "updated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }
    tmp = path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(path)


def _public(cfg: dict[str, Any]) -> dict[str, Any]:
    try:
        webhook_ok = bool(state.load_config().get("webhook"))
    except Exception:  # noqa: BLE001
        webhook_ok = False
    return {
        "symbol": cfg.get("symbol", ""),
        "name": cfg.get("name", ""),
        "sound": bool(cfg.get("sound", True)),
        "feishu": bool(cfg.get("feishu", False)),
        "webhook_configured": webhook_ok,
    }


def boot() -> dict[str, Any]:
    """页面初始化 / 全局监控启动时读取配置与交易时段，不访问行情。"""
    try:
        session = intraday.session_status()
    except Exception:  # noqa: BLE001
        session = {"allowed": False, "phase": "", "message": ""}
    return {"ok": True, "settings": _public(load_settings()), "session": session}


# ── 设置重点股票 / 开关 ──

def set_focus(query: str) -> dict[str, Any]:
    """按代码或名称设置重点监控股票；解析失败抛 stock_detail.StockLookupError。"""
    symbol, suggestions = stock_detail.resolve_symbol(query)
    if not symbol:
        raise stock_detail.StockLookupError(
            "找到多只匹配股票，请输入 6 位代码：" + "、".join(f"{x['symbol']} {x['name']}" for x in suggestions[:5]),
            suggestions,
        )
    cfg = load_settings()
    names = {}
    try:
        names = stock_detail._stock_names()  # noqa: SLF001
    except Exception:  # noqa: BLE001
        pass
    cfg["symbol"] = symbol
    cfg["name"] = str(names.get(symbol) or "")
    save_settings(cfg)
    reset_monitor()
    return _public(cfg)


def update_settings(*, sound: bool | None = None, feishu: bool | None = None, clear: bool = False) -> dict[str, Any]:
    cfg = load_settings()
    if clear:
        cfg["symbol"] = ""
        cfg["name"] = ""
        reset_monitor()
    if sound is not None:
        cfg["sound"] = bool(sound)
    if feishu is not None:
        cfg["feishu"] = bool(feishu)
    save_settings(cfg)
    return {"ok": True, "settings": _public(cfg), "cleared": bool(clear)}


# ── 飞书卡片 ──

def _num(v: Any) -> float:
    try:
        return float(v)
    except (TypeError, ValueError):
        return 0.0


def _feishu_payload(detail: dict[str, Any], ev: dict[str, Any]) -> dict[str, Any]:
    symbol = str(detail.get("symbol") or "")
    name = str(detail.get("name") or "")
    is_b = ev.get("type") == "B"
    q = detail.get("quote") or {}
    reason = ev.get("reason") or "、".join(ev.get("rules") or []) or "满足统一 B/S 条件"
    content = "\n".join(
        [
            f"**股票**：{name}（{symbol}）",
            f"**信号**：{'买点 B' if is_b else '卖点 S'}（统一四套公式合并）",
            f"**时间**：{detail.get('date', '')} {ev.get('time', '')}",
            f"**触发价**：{_num(ev.get('price')):.2f}　现价：{_num(q.get('price')):.2f}（{_num(q.get('change_rate')):+.2f}%）",
            f"**命中条件**：{reason}",
            "**说明**：重点监控实时提醒，仅作公式信号提示，不构成买卖建议。",
        ]
    )
    return {
        "msg_type": "interactive",
        "card": {
            "header": {
                "title": {
                    "tag": "plain_text",
                    "content": f"重点监控{'买点 B' if is_b else '卖点 S'} · {name} {symbol}",
                },
                "template": "red" if is_b else "green",
            },
            "elements": [{"tag": "div", "text": {"tag": "lark_md", "content": content}}],
        },
    }


def _send_feishu(webhook: str, detail: dict[str, Any], ev: dict[str, Any]) -> tuple[bool, str]:
    payload = _feishu_payload(detail, ev)
    try:
        resp = requests.post(webhook, json=payload, timeout=8)
        try:
            body = resp.json()
        except ValueError:
            body = {}
        if resp.status_code != 200 or (isinstance(body, dict) and body.get("code") not in (0, None)):
            code = body.get("code") if isinstance(body, dict) else ""
            return False, f"飞书推送失败：HTTP {resp.status_code}" + (f" / 飞书返回 {code}" if code not in (None, "") else "")
        return True, ""
    except requests.RequestException as exc:
        return False, f"飞书推送失败：{type(exc).__name__}"


# ── 刷新与事件比较 ──

def _event_key(day: str, ev: dict[str, Any]) -> str:
    return f"{day}|{ev.get('time', '')}|{ev.get('type', '')}"


def refresh() -> dict[str, Any]:
    with _REFRESH_LOCK:
        return _do_refresh()


def _do_refresh() -> dict[str, Any]:
    cfg = load_settings()
    settings = _public(cfg)
    now_ts = _now_ts()
    now = datetime.fromtimestamp(now_ts)
    try:
        session = intraday.session_status(now)
    except Exception:  # noqa: BLE001
        session = {"allowed": False, "phase": "", "message": ""}

    def fail(msg: str, code: str = "") -> dict[str, Any]:
        out: dict[str, Any] = {
            "ok": False,
            "code": code,
            "error": msg,
            "message": msg,
            "settings": settings,
            "session": session,
            "detail": None,
            "new_events": [],
            "baseline": "",
            "feishu": {"sent": 0, "error": ""},
            "refreshed_at": now.strftime("%Y-%m-%d %H:%M:%S"),
            "ts": round(now_ts, 3),
        }
        return out

    symbol = str(cfg.get("symbol") or "")
    if not symbol:
        return fail("尚未设置重点监控股票，请先搜索代码或名称并点「设为重点监控」", code="no_symbol")

    try:
        detail = stock_detail.get_stock_detail(symbol)
    except stock_detail.StockLookupError as exc:
        return fail(str(exc), code="not_found")
    except Exception as exc:  # noqa: BLE001
        raw = str(exc)
        msg = raw if raw.startswith("实时行情获取失败") else f"实时行情获取失败：{raw}"
        return fail(msg, code="fetch_failed")

    day = str(detail.get("date") or now.strftime("%Y-%m-%d"))
    events = list(detail.get("events") or [])
    keys = {_event_key(day, e) for e in events}
    new_events: list[dict[str, Any]] = []
    baseline = "ok"

    with _LOCK:
        if _MON["symbol"] != symbol or _MON["day"] != day:
            baseline = "first" if not _MON["symbol"] else "new_day"
            _MON.update({"symbol": symbol, "day": day, "keys": set(keys), "ts": now_ts})
        elif now_ts - float(_MON["ts"] or 0.0) > _BASELINE_GAP_SEC:
            baseline = "reset"
            _MON.update({"keys": set(keys), "ts": now_ts})
        else:
            prev_keys: set[str] = set(_MON["keys"])
            new_events = [e for e in events if _event_key(day, e) not in prev_keys]
            prev_keys.update(keys)
            _MON.update({"keys": prev_keys, "ts": now_ts})

    # 名称以行情为准回写
    if detail.get("name") and detail.get("name") != cfg.get("name"):
        cfg["name"] = str(detail["name"])
        save_settings(cfg)
        settings["name"] = cfg["name"]

    feishu_sent = 0
    feishu_error = ""
    if new_events and settings["feishu"]:
        webhook = ""
        try:
            webhook = str(state.load_config().get("webhook") or "").strip()
        except Exception:  # noqa: BLE001
            webhook = ""
        if not webhook:
            feishu_error = "尚未配置飞书 Webhook，可在「设置 → 飞书推送」配置"
        else:
            for ev in new_events:
                ok, msg = _send_feishu(webhook, detail, ev)
                if ok:
                    feishu_sent += 1
                else:
                    feishu_error = msg
                    break

    return {
        "ok": True,
        "code": "",
        "error": "",
        "message": "",
        "settings": settings,
        "session": detail.get("session") or session,
        "detail": detail,
        "new_events": new_events,
        "baseline": baseline,
        "feishu": {"sent": feishu_sent, "error": feishu_error},
        "refreshed_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "ts": round(_now_ts(), 3),
    }
