"""重点监控：同时盯住多只股票的实时 B/S 买点 / 卖点，新触发时返回给前端提醒并按开关推飞书。

- 配置（重点股票列表、当前查看股票、提示音、飞书推送）保存在数据目录 focus.json；
  兼容旧版单只字段 symbol，首次读取自动迁移成 symbols 列表。
- 每次 refresh() 并发获取列表中每只股票的实时分时 / 报价 / 统一 B/S 事件，与各自上一轮已见事件比较，
  只把新增事件当作新触发；每只股票独立建立基线，首次加入、跨交易日或间隔超过 5 分钟只建立基线不误报。
- 飞书推送复用 config.json 里已配置的 Webhook（与选股推送同一机器人），失败只返回说明不抛异常。
"""

from __future__ import annotations

import json
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from typing import Any

import requests

from sequoia_x.app import intraday, paths, state, stock_detail

MAX_WATCH = 10
_BASELINE_GAP_SEC = 300.0
_REFRESH_LOCK = threading.Lock()
_LOCK = threading.Lock()
_MON: dict[str, dict[str, Any]] = {}


def _now_ts() -> float:
    return time.time()


def reset_monitor() -> None:
    """清空全部股票的事件基线（取消全部监控 / 测试用）。"""
    with _LOCK:
        _MON.clear()


def reset_symbol(symbol: str) -> None:
    """移除某只股票的基线状态。"""
    with _LOCK:
        _MON.pop(symbol, None)


# ── 配置读写 ──

def _focus_path():
    return paths.data_dir() / "focus.json"


def _clean_symbols(raw: Any) -> list[dict[str, str]]:
    out: list[dict[str, str]] = []
    seen: set[str] = set()
    if not isinstance(raw, list):
        return out
    for item in raw:
        if isinstance(item, dict):
            sym = str(item.get("symbol") or "").strip()
            name = str(item.get("name") or "").strip()
        elif isinstance(item, str):
            sym, name = item.strip(), ""
        else:
            continue
        if not (sym.isdigit() and len(sym) == 6) or sym in seen:
            continue
        seen.add(sym)
        out.append({"symbol": sym, "name": name})
        if len(out) >= MAX_WATCH:
            break
    return out


def load_settings() -> dict[str, Any]:
    cfg: dict[str, Any] = {"symbols": [], "selected": "", "sound": True, "feishu": False}
    path = _focus_path()
    if path.exists():
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except Exception:  # noqa: BLE001
            data = {}
        if isinstance(data, dict):
            if isinstance(data.get("symbols"), list):
                cfg["symbols"] = _clean_symbols(data["symbols"])
            elif data.get("symbol"):
                cfg["symbols"] = _clean_symbols([{"symbol": data.get("symbol"), "name": data.get("name") or ""}])
            syms = [x["symbol"] for x in cfg["symbols"]]
            sel = str(data.get("selected") or "").strip()
            if sel not in syms:
                sel = syms[0] if syms else ""
            cfg["selected"] = sel
            if "sound" in data:
                cfg["sound"] = bool(data["sound"])
            if "feishu" in data:
                cfg["feishu"] = bool(data["feishu"])
    return cfg


def save_settings(cfg: dict[str, Any]) -> None:
    path = _focus_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "symbols": _clean_symbols(cfg.get("symbols") or []),
        "selected": str(cfg.get("selected") or ""),
        "sound": bool(cfg.get("sound", True)),
        "feishu": bool(cfg.get("feishu", False)),
        "updated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }
    tmp = path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(path)


def _name_of(cfg: dict[str, Any], symbol: str) -> str:
    for item in cfg.get("symbols") or []:
        if item["symbol"] == symbol:
            return item.get("name") or ""
    return ""


def _public(cfg: dict[str, Any]) -> dict[str, Any]:
    try:
        webhook_ok = bool(state.load_config().get("webhook"))
    except Exception:  # noqa: BLE001
        webhook_ok = False
    return {
        "symbols": [{"symbol": x["symbol"], "name": x.get("name") or ""} for x in (cfg.get("symbols") or [])],
        "selected": cfg.get("selected") or "",
        "sound": bool(cfg.get("sound", True)),
        "feishu": bool(cfg.get("feishu", False)),
        "webhook_configured": webhook_ok,
        "max_watch": MAX_WATCH,
    }


def boot() -> dict[str, Any]:
    """页面初始化 / 全局监控启动时读取配置与交易时段，不访问行情。"""
    try:
        session = intraday.session_status()
    except Exception:  # noqa: BLE001
        session = {"allowed": False, "phase": "", "message": ""}
    return {"ok": True, "settings": _public(load_settings()), "session": session}


# ── 添加 / 移除 / 选择重点股票与开关 ──

def set_focus(query: str) -> dict[str, Any]:
    """按代码或名称添加（或选中）重点监控股票；解析失败抛 stock_detail.StockLookupError。"""
    symbol, suggestions = stock_detail.resolve_symbol(query)
    if not symbol:
        raise stock_detail.StockLookupError(
            "找到多只匹配股票，请输入 6 位代码：" + "、".join(f"{x['symbol']} {x['name']}" for x in suggestions[:5]),
            suggestions,
        )
    cfg = load_settings()
    items = cfg["symbols"]
    exists = any(x["symbol"] == symbol for x in items)
    if not exists:
        if len(items) >= MAX_WATCH:
            raise ValueError(f"最多同时监控 {MAX_WATCH} 只重点股票，请先移除部分再添加")
        names = {}
        try:
            names = stock_detail._stock_names()  # noqa: SLF001
        except Exception:  # noqa: BLE001
            pass
        items.append({"symbol": symbol, "name": str(names.get(symbol) or "")})
        reset_symbol(symbol)
    cfg["selected"] = symbol
    save_settings(cfg)
    return _public(cfg)


def update_settings(
    *,
    sound: bool | None = None,
    feishu: bool | None = None,
    clear: bool = False,
    remove: str | None = None,
    select: str | None = None,
) -> dict[str, Any]:
    cfg = load_settings()
    removed = ""
    cleared = False
    if clear:
        cfg["symbols"] = []
        cfg["selected"] = ""
        reset_monitor()
        cleared = True
    if remove:
        sym = str(remove).strip()
        before = len(cfg["symbols"])
        cfg["symbols"] = [x for x in cfg["symbols"] if x["symbol"] != sym]
        if len(cfg["symbols"]) != before:
            removed = sym
            reset_symbol(sym)
            if cfg["selected"] == sym:
                cfg["selected"] = cfg["symbols"][0]["symbol"] if cfg["symbols"] else ""
    if select is not None:
        sym = str(select).strip()
        if any(x["symbol"] == sym for x in cfg["symbols"]):
            cfg["selected"] = sym
    if sound is not None:
        cfg["sound"] = bool(sound)
    if feishu is not None:
        cfg["feishu"] = bool(feishu)
    save_settings(cfg)
    return {"ok": True, "settings": _public(cfg), "cleared": cleared, "removed": removed}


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
    now_ts = _now_ts()
    now = datetime.fromtimestamp(now_ts)
    try:
        session = intraday.session_status(now)
    except Exception:  # noqa: BLE001
        session = {"allowed": False, "phase": "", "message": ""}
    symbols = list(cfg.get("symbols") or [])
    settings = _public(cfg)

    if not symbols:
        msg = "尚未添加重点监控股票，请先搜索代码或名称并添加"
        return {
            "ok": False,
            "code": "no_symbol",
            "error": msg,
            "message": msg,
            "settings": settings,
            "session": session,
            "stocks": [],
            "new_events": [],
            "feishu": {"sent": 0, "error": ""},
            "refreshed_at": now.strftime("%Y-%m-%d %H:%M:%S"),
            "ts": round(now_ts, 3),
        }

    sym_list = [x["symbol"] for x in symbols]

    def fetch(sym: str) -> tuple[str, dict[str, Any] | None, Exception | None]:
        try:
            return sym, stock_detail.get_stock_detail(sym), None
        except Exception as exc:  # noqa: BLE001
            return sym, None, exc

    workers = min(4, len(sym_list))
    with ThreadPoolExecutor(max_workers=workers) as ex:
        fetched = list(ex.map(fetch, sym_list))

    entries: list[dict[str, Any]] = []
    name_updates: dict[str, str] = {}
    first_session: dict[str, Any] | None = None
    any_ok = False
    first_error = ""
    for sym, detail, exc in fetched:
        name = _name_of(cfg, sym)
        if exc is not None or detail is None:
            raw = str(exc) if exc is not None else "实时行情获取失败"
            msg = raw if raw.startswith("实时行情获取失败") else f"实时行情获取失败：{raw}"
            if not first_error:
                first_error = msg
            entries.append(
                {
                    "symbol": sym,
                    "name": name,
                    "ok": False,
                    "error": msg,
                    "detail": None,
                    "new_events": [],
                    "baseline": "",
                    "feishu_sent": 0,
                    "feishu_error": "",
                }
            )
            continue
        any_ok = True
        if not first_session and detail.get("session"):
            first_session = detail.get("session")
        day = str(detail.get("date") or now.strftime("%Y-%m-%d"))
        events = list(detail.get("events") or [])
        keys = {_event_key(day, e) for e in events}
        new_events: list[dict[str, Any]] = []
        baseline = "ok"
        with _LOCK:
            mon = _MON.get(sym)
            if not mon or mon.get("day") != day:
                baseline = "first" if not mon else "new_day"
                _MON[sym] = {"day": day, "keys": set(keys), "ts": now_ts}
            elif now_ts - float(mon.get("ts") or 0.0) > _BASELINE_GAP_SEC:
                baseline = "reset"
                mon["keys"] = set(keys)
                mon["ts"] = now_ts
            else:
                prev_keys: set[str] = set(mon.get("keys") or set())
                new_events = [e for e in events if _event_key(day, e) not in prev_keys]
                prev_keys.update(keys)
                mon["keys"] = prev_keys
                mon["ts"] = now_ts
        if detail.get("name") and detail.get("name") != name:
            name_updates[sym] = str(detail["name"])
            name = str(detail["name"])
        entries.append(
            {
                "symbol": sym,
                "name": name,
                "ok": True,
                "error": "",
                "detail": detail,
                "new_events": new_events,
                "baseline": baseline,
                "feishu_sent": 0,
                "feishu_error": "",
            }
        )

    if name_updates:
        for item in cfg["symbols"]:
            if item["symbol"] in name_updates:
                item["name"] = name_updates[item["symbol"]]
        save_settings(cfg)
        settings = _public(cfg)

    flat_new: list[dict[str, Any]] = []
    for ent in entries:
        if not ent["ok"]:
            continue
        day = str((ent["detail"] or {}).get("date") or "")
        for ev in ent["new_events"]:
            flat_new.append({"symbol": ent["symbol"], "name": ent["name"], "date": day, "event": ev})

    feishu_sent = 0
    feishu_error = ""
    if flat_new and settings["feishu"]:
        webhook = ""
        try:
            webhook = str(state.load_config().get("webhook") or "").strip()
        except Exception:  # noqa: BLE001
            webhook = ""
        if not webhook:
            feishu_error = "尚未配置飞书 Webhook，可在「设置 → 飞书推送」配置"
            for ent in entries:
                if ent["new_events"]:
                    ent["feishu_error"] = feishu_error
        else:
            entry_by_sym = {e["symbol"]: e for e in entries if e["ok"]}
            for item in flat_new:
                ent = entry_by_sym.get(item["symbol"])
                if not ent:
                    continue
                ok, msg = _send_feishu(webhook, ent["detail"], item["event"])
                if ok:
                    feishu_sent += 1
                    ent["feishu_sent"] += 1
                else:
                    feishu_error = feishu_error or msg
                    ent["feishu_error"] = msg

    error = "" if any_ok else (first_error or "实时行情获取失败")
    return {
        "ok": any_ok,
        "code": "" if any_ok else "fetch_failed",
        "error": error,
        "message": "",
        "settings": settings,
        "session": first_session or session,
        "stocks": entries,
        "new_events": flat_new,
        "feishu": {"sent": feishu_sent, "error": feishu_error},
        "refreshed_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "ts": round(_now_ts(), 3),
    }
