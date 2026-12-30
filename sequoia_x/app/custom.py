"""自定义条件策略：条件积木、校验、持久化、导入导出与批量求值。

每个策略由若干条件组成，条件支持数值指标比较和 K 线形态判断，
策略级支持「全部满足（AND）」或「任一满足（OR）」，单个条件可勾选取反。
策略保存在数据目录的 custom_strategies.json，随选股任务一起执行。
"""

from __future__ import annotations

import json
import math
import os
import re
import secrets
import sqlite3
import time
from datetime import datetime
from typing import Any

import numpy as np
import pandas as pd

from sequoia_x.app import paths

CATALOG_VERSION = 1
MAX_CONDITIONS = 20
NAME_MAX = 24

OPS = [">=", ">", "<=", "<", "=="]
_OP_MAP = {
    ">=": lambda a, b: a >= b,
    ">": lambda a, b: a > b,
    "<=": lambda a, b: a <= b,
    "<": lambda a, b: a < b,
    "==": lambda a, b: a == b,
}

# 指标目录：向后端校验和前端条件编辑器同时提供元数据。
# params 里的 min/max 为闭区间；kind=numeric 时有 op/value，pattern 时只需要 params。
CATALOG: list[dict[str, Any]] = [
    {
        "type": "pct_change",
        "label": "{days}日涨跌幅",
        "group": "价格",
        "unit": "%",
        "kind": "numeric",
        "params": [{"key": "days", "label": "天数", "default": 1, "min": 1, "max": 250}],
        "default_op": ">=",
        "default_value": 5,
        "hint": "最新收盘价相对 N 个交易日前收盘价的涨跌幅；1 表示当日涨跌幅",
    },
    {
        "type": "price",
        "label": "收盘价",
        "group": "价格",
        "unit": "元",
        "kind": "numeric",
        "params": [],
        "default_op": ">=",
        "default_value": 10,
        "hint": "最新交易日收盘价",
    },
    {
        "type": "candle_body",
        "label": "K线实体涨跌",
        "group": "价格",
        "unit": "%",
        "kind": "numeric",
        "params": [],
        "default_op": ">=",
        "default_value": 0,
        "hint": "收盘相对开盘的涨跌幅，正值收阳、负值收阴",
    },
    {
        "type": "open_pct",
        "label": "开盘涨跌幅",
        "group": "价格",
        "unit": "%",
        "kind": "numeric",
        "params": [],
        "default_op": ">=",
        "default_value": 0,
        "hint": "今日开盘价相对昨日收盘价",
    },
    {
        "type": "amplitude",
        "label": "当日振幅",
        "group": "价格",
        "unit": "%",
        "kind": "numeric",
        "params": [],
        "default_op": ">=",
        "default_value": 5,
        "hint": "(今日最高 - 今日最低) / 昨日收盘",
    },
    {
        "type": "volume_ratio",
        "label": "量比（较昨日）",
        "group": "成交量能",
        "unit": "倍",
        "kind": "numeric",
        "params": [],
        "default_op": ">=",
        "default_value": 2,
        "hint": "今日成交量 / 昨日成交量",
    },
    {
        "type": "vol_vs_ma",
        "label": "量能比（较{period}日均量）",
        "group": "成交量能",
        "unit": "倍",
        "kind": "numeric",
        "params": [{"key": "period", "label": "均量天数", "default": 20, "min": 2, "max": 120}],
        "default_op": ">=",
        "default_value": 1.5,
        "hint": "今日成交量 / 前 N 个交易日均量（不含今日）",
    },
    {
        "type": "amount_ratio",
        "label": "成交额比（较{period}日均额）",
        "group": "成交量能",
        "unit": "倍",
        "kind": "numeric",
        "params": [{"key": "period", "label": "均额天数", "default": 20, "min": 2, "max": 120}],
        "default_op": ">=",
        "default_value": 1.5,
        "hint": "今日成交额 / 前 N 个交易日均额（不含今日）",
    },
    {
        "type": "turnover_yi",
        "label": "成交额",
        "group": "成交量能",
        "unit": "亿元",
        "kind": "numeric",
        "params": [],
        "default_op": ">=",
        "default_value": 1,
        "hint": "今日成交额（亿元）",
    },
    {
        "type": "close_vs_ma",
        "label": "收盘相对{period}日均线",
        "group": "趋势均线",
        "unit": "%",
        "kind": "numeric",
        "params": [{"key": "period", "label": "均线天数", "default": 20, "min": 2, "max": 250}],
        "default_op": ">=",
        "default_value": 0,
        "hint": "(收盘 / N 日均线 - 1) × 100，≥0 表示站上均线",
    },
    {
        "type": "ma_spread",
        "label": "MA{short}相对MA{long}",
        "group": "趋势均线",
        "unit": "%",
        "kind": "numeric",
        "params": [
            {"key": "short", "label": "短均线", "default": 5, "min": 2, "max": 120},
            {"key": "long", "label": "长均线", "default": 20, "min": 3, "max": 250},
        ],
        "default_op": ">=",
        "default_value": 0,
        "hint": "(短均线 / 长均线 - 1) × 100，≥0 表示短均线在上",
    },
    {
        "type": "close_vs_high",
        "label": "收盘相对前{period}日最高",
        "group": "突破位置",
        "unit": "%",
        "kind": "numeric",
        "params": [{"key": "period", "label": "天数", "default": 20, "min": 2, "max": 250}],
        "default_op": ">=",
        "default_value": 0,
        "hint": "收盘 / 前 N 日最高价（不含今日）- 1，≥0 表示创 N 日新高",
    },
    {
        "type": "close_vs_low",
        "label": "收盘距前{period}日最低",
        "group": "突破位置",
        "unit": "%",
        "kind": "numeric",
        "params": [{"key": "period", "label": "天数", "default": 20, "min": 2, "max": 250}],
        "default_op": "<=",
        "default_value": 5,
        "hint": "收盘 / 前 N 日最低价（不含今日）- 1，越小越接近前低",
    },
    {
        "type": "range_pct",
        "label": "{period}日振幅",
        "group": "形态",
        "unit": "%",
        "kind": "numeric",
        "params": [{"key": "period", "label": "天数", "default": 10, "min": 2, "max": 120}],
        "default_op": "<=",
        "default_value": 15,
        "hint": "(N 日最高 - N 日最低) / N 日最低 × 100，用于刻画横盘收敛",
    },
    {
        "type": "limit_up",
        "label": "今日涨停",
        "group": "K线形态",
        "unit": "",
        "kind": "pattern",
        "params": [],
        "hint": "按板块涨停幅度判断（主板 9.5%、创业板/科创板 19.5%、北交所 29.5%）",
    },
    {
        "type": "limit_down",
        "label": "今日跌停",
        "group": "K线形态",
        "unit": "",
        "kind": "pattern",
        "params": [],
        "hint": "按板块跌停幅度判断",
    },
    {
        "type": "prev_limit_up",
        "label": "昨日涨停",
        "group": "K线形态",
        "unit": "",
        "kind": "pattern",
        "params": [],
        "hint": "前一个交易日涨停",
    },
    {
        "type": "bullish",
        "label": "今日收阳",
        "group": "K线形态",
        "unit": "",
        "kind": "pattern",
        "params": [],
        "hint": "今日收盘价高于开盘价",
    },
    {
        "type": "bearish",
        "label": "今日收阴",
        "group": "K线形态",
        "unit": "",
        "kind": "pattern",
        "params": [],
        "hint": "今日收盘价低于开盘价",
    },
    {
        "type": "gap_up",
        "label": "今日跳空高开",
        "group": "K线形态",
        "unit": "",
        "kind": "pattern",
        "params": [],
        "hint": "今日开盘价高于昨日收盘价",
    },
    {
        "type": "support_hold",
        "label": "最低价不破昨收",
        "group": "K线形态",
        "unit": "",
        "kind": "pattern",
        "params": [],
        "hint": "今日最低价 ≥ 昨日收盘价",
    },
    {
        "type": "ma_golden_cross",
        "label": "MA{short}上穿MA{long}（金叉）",
        "group": "趋势均线",
        "unit": "",
        "kind": "pattern",
        "params": [
            {"key": "short", "label": "短均线", "default": 5, "min": 2, "max": 120},
            {"key": "long", "label": "长均线", "default": 20, "min": 3, "max": 250},
        ],
        "hint": "昨日短均线 ≤ 长均线，今日短均线 > 长均线",
    },
    {
        "type": "rps",
        "label": "{period}日RPS排名",
        "group": "相对强弱",
        "unit": "分位",
        "kind": "numeric",
        "params": [{"key": "period", "label": "天数", "default": 120, "min": 20, "max": 250}],
        "default_op": ">=",
        "default_value": 90,
        "hint": "全市场 N 日涨幅排名分位（0~100），90 表示强于全市场 90% 的股票；按最新交易日横截面计算",
    },
    {
        "type": "private_placement",
        "label": "近期有定增公告",
        "group": "事件",
        "unit": "",
        "kind": "pattern",
        "params": [],
        "hint": "近 7 天存在定向增发公告（依赖公告数据源，离线时无法命中）",
    },
    {
        "type": "ma_bull_align",
        "label": "均线多头排列（MA{p1}>MA{p2}>MA{p3}>MA{p4}）",
        "group": "趋势均线",
        "unit": "",
        "kind": "pattern",
        "params": [
            {"key": "p1", "label": "短均线", "default": 5, "min": 2, "max": 120},
            {"key": "p2", "label": "次短均线", "default": 10, "min": 3, "max": 150},
            {"key": "p3", "label": "中均线", "default": 20, "min": 4, "max": 200},
            {"key": "p4", "label": "长均线", "default": 60, "min": 5, "max": 250},
        ],
        "hint": " MA{p1} > MA{p2} > MA{p3} > MA{p4} 严格多头排列（收盘价均线）",
    },
    {
        "type": "main_net_inflow",
        "label": "近5日主力净流入",
        "group": "资金流向",
        "unit": "亿元",
        "kind": "numeric",
        "params": [],
        "default_op": ">",
        "default_value": 0,
        "hint": "东方财富口径主力（超大单+大单）近5个交易日净流入合计；盘中为实时值，>0 表示近期主力净买入；依赖网络资金流数据，取不到时该条件不成立",
    },
]
CATALOG_MAP: dict[str, dict[str, Any]] = {c["type"]: c for c in CATALOG}


def catalog() -> list[dict[str, Any]]:
    return [json.loads(json.dumps(c)) for c in CATALOG]


# ── 持久化 ──

def strategies_path():
    return paths.data_dir() / "custom_strategies.json"


STORE_VERSION = 3


def _read_store() -> tuple[list[Any], bool, int]:
    path = strategies_path()
    if not path.exists():
        return [], False, 0
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return [], False, 0
    if isinstance(data, dict):
        items = data.get("strategies")
        seeded = bool(data.get("builtins_seeded"))
        try:
            version = int(data.get("version") or 1)
        except (TypeError, ValueError):
            version = 1
    else:
        items, seeded, version = data, False, 1
    if not isinstance(items, list):
        items = []
    return items, seeded, version


def _migrate_builtins(items: list[dict[str, Any]], version: int) -> list[dict[str, Any]]:
    """旧策略库升级：只补新增的内置策略，不恢复用户已删除或修改过的旧内置策略。"""
    out = list(items)
    existing = {x["id"] for x in out}
    if version < 3 and "VolumeMainForceBullStrategy" not in existing:
        default = next(d for d in _builtin_defaults() if d["id"] == "VolumeMainForceBullStrategy")
        idx = next((i for i, x in enumerate(out) if x["id"] == "TripleVolumeStrategy"), None)
        if idx is not None:
            out.insert(idx + 1, default)
        else:
            custom_idx = next((i for i, x in enumerate(out) if x["id"] not in BUILTIN_KEYS), len(out))
            out.insert(custom_idx, default)
    return out


def _load_raw() -> list[dict[str, Any]]:
    raw_items, seeded, version = _read_store()
    out: list[dict[str, Any]] = []
    for item in raw_items:
        if not isinstance(item, dict):
            continue
        try:
            out.append(_normalize(item, keep_id=True))
        except Exception:
            continue
    if not seeded:
        # 首次运行：把 9 个内置策略写入同一份策略库，之后与自定义策略一样可增删改查
        out = _seed_builtins(out)
        _save_all(out)
    elif version < STORE_VERSION:
        out = _migrate_builtins(out, version)
        _save_all(out)
    return out


def _save_all(items: list[dict[str, Any]]) -> None:
    path = strategies_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "version": STORE_VERSION,
        "builtins_seeded": True,
        "updated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "strategies": items,
    }
    tmp = path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(path)


def list_strategies() -> list[dict[str, Any]]:
    items = _load_raw()
    for item in items:
        _decorate(item)
    return items


def enabled_strategies() -> list[dict[str, Any]]:
    return [s for s in list_strategies() if s.get("enabled", True)]


def get_strategy(strategy_id: str) -> dict[str, Any] | None:
    for item in list_strategies():
        if item["id"] == strategy_id:
            return item
    return None


def strategy_key(strategy_id: str) -> str:
    # 内置策略沿用原有 key（如 MaVolumeStrategy），保持历史记录与飞书路由兼容
    if strategy_id in BUILTIN_KEYS:
        return strategy_id
    return f"custom_{strategy_id}"


def id_from_key(key: str) -> str:
    if key in BUILTIN_KEYS:
        return key
    return key[len("custom_"):] if key.startswith("custom_") else ""


def _normalize(raw: dict[str, Any], keep_id: bool = True) -> dict[str, Any]:
    if not isinstance(raw, dict):
        raise ValueError("策略格式不正确")
    name = str(raw.get("name") or "").strip()
    if not name:
        raise ValueError("策略名称不能为空")
    if len(name) > NAME_MAX:
        raise ValueError(f"策略名称不能超过 {NAME_MAX} 个字")
    logic = str(raw.get("logic") or "AND").upper()
    if logic not in ("AND", "OR"):
        raise ValueError("组合方式只能是 AND 或 OR")
    desc = str(raw.get("description") or "").strip()[:200]
    conds_raw = raw.get("conditions")
    if not isinstance(conds_raw, list) or not conds_raw:
        raise ValueError("至少需要添加一个条件")
    if len(conds_raw) > MAX_CONDITIONS:
        raise ValueError(f"条件数量不能超过 {MAX_CONDITIONS} 个")
    conds: list[dict[str, Any]] = []
    for idx, c in enumerate(conds_raw, start=1):
        conds.append(_normalize_condition(c, idx))
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    existing_id = str(raw.get("id") or "").strip() if keep_id else ""
    if existing_id and not re.fullmatch(r"[A-Za-z0-9_-]{4,32}", existing_id):
        existing_id = ""
    sid = existing_id or secrets.token_hex(4)
    return {
        "id": sid,
        "name": name,
        "description": desc,
        "logic": logic,
        "conditions": conds,
        "enabled": bool(raw.get("enabled", True)),
        "created_at": str(raw.get("created_at") or now),
        "updated_at": now,
    }


def _normalize_condition(raw: Any, idx: int) -> dict[str, Any]:
    if not isinstance(raw, dict):
        raise ValueError(f"第 {idx} 个条件格式不正确")
    ctype = str(raw.get("type") or "").strip()
    meta = CATALOG_MAP.get(ctype)
    if not meta:
        raise ValueError(f"第 {idx} 个条件类型不支持：{ctype or '空'}")
    out: dict[str, Any] = {"type": ctype, "not": bool(raw.get("not", False))}
    for p in meta.get("params", []):
        key = p["key"]
        val_raw = raw.get(key, p["default"])
        if isinstance(val_raw, bool):
            raise ValueError(f"第 {idx} 个条件的「{p['label']}」必须是数字")
        try:
            val = int(float(val_raw))
        except (TypeError, ValueError):
            raise ValueError(f"第 {idx} 个条件的「{p['label']}」必须是数字") from None
        if val < int(p["min"]) or val > int(p["max"]):
            raise ValueError(
                f"第 {idx} 个条件的「{p['label']}」需在 {p['min']}~{p['max']} 之间"
            )
        out[key] = val
    # 交叉参数校验
    if ctype in ("ma_spread", "ma_golden_cross") and out["short"] >= out["long"]:
        raise ValueError(f"第 {idx} 个条件的短均线必须小于长均线")
    if ctype == "ma_bull_align" and not (out["p1"] < out["p2"] < out["p3"] < out["p4"]):
        raise ValueError(f"第 {idx} 个条件的均线周期需从小到大递增")
    if meta["kind"] == "numeric":
        op = str(raw.get("op") or meta["default_op"]).strip()
        if op not in _OP_MAP:
            raise ValueError(f"第 {idx} 个条件的比较符号不支持：{op}")
        val_raw = raw.get("value", meta["default_value"])
        if isinstance(val_raw, bool):
            raise ValueError(f"第 {idx} 个条件的阈值必须是数字")
        try:
            value = float(val_raw)
        except (TypeError, ValueError):
            raise ValueError(f"第 {idx} 个条件的阈值必须是数字") from None
        if not math.isfinite(value) or abs(value) > 1e12:
            raise ValueError(f"第 {idx} 个条件的阈值超出范围")
        # 整数值去掉小数点，便于导出与展示
        if value == int(value):
            value = int(value)
        out["op"] = op
        out["value"] = value
    return out


def _fmt_num(v: float | int) -> str:
    if isinstance(v, float) and v == int(v):
        return str(int(v))
    return f"{v:.6g}"


def _cond_label(meta: dict[str, Any], cond: dict[str, Any]) -> str:
    label = meta["label"]
    for p in meta.get("params", []):
        label = label.replace("{" + p["key"] + "}", str(cond.get(p["key"], p["default"])))
    return label


def describe_condition(cond: dict[str, Any]) -> str:
    meta = CATALOG_MAP.get(cond.get("type", ""))
    if not meta:
        return str(cond.get("type", ""))
    label = _cond_label(meta, cond)
    if meta["kind"] == "numeric":
        unit = meta.get("unit", "")
        text = f"{label} {cond.get('op', '')} {_fmt_num(cond.get('value', 0))}{unit}"
    else:
        text = label
    return ("非（" + text + "）") if cond.get("not") else text


def summary_of(strategy: dict[str, Any]) -> str:
    joiner = " 且 " if strategy.get("logic") == "AND" else " 或 "
    return joiner.join(describe_condition(c) for c in strategy.get("conditions", []))


# 内置策略默认定义：首次运行写入策略库，之后与自定义策略一样支持增删改查、启停、导入导出。
_BUILTIN_DEFS: list[dict[str, Any]] = [
    {
        "key": "MaVolumeStrategy",
        "label": "均线放量",
        "short_reason": "均线金叉+放量",
        "reason": "5日均线上穿20日均线；成交量超过20日均量1.5倍",
        "template": {
            "logic": "AND",
            "conditions": [
                {"type": "ma_golden_cross", "short": 5, "long": 20, "not": False},
                {"type": "vol_vs_ma", "period": 20, "op": ">=", "value": 1.5, "not": False},
            ],
        },
    },
    {
        "key": "TurtleTradeStrategy",
        "label": "海龟突破",
        "short_reason": "突破20日高+成交过亿",
        "reason": "突破前20日最高价；成交额超过1亿元；收阳且上涨",
        "template": {
            "logic": "AND",
            "conditions": [
                {"type": "close_vs_high", "period": 20, "op": ">", "value": 0, "not": False},
                {"type": "turnover_yi", "op": ">=", "value": 1, "not": False},
                {"type": "bullish", "not": False},
                {"type": "pct_change", "days": 1, "op": ">", "value": 0, "not": False},
            ],
        },
    },
    {
        "key": "HighTightFlagStrategy",
        "label": "高窄旗形",
        "short_reason": "高窄旗形+缩量",
        "reason": "40日区间涨幅超60%；近10日振幅低于15%；今日缩量至20日均量0.6倍以下",
        "template": {
            "logic": "AND",
            "conditions": [
                {"type": "pct_change", "days": 40, "op": ">=", "value": 60, "not": False},
                {"type": "range_pct", "period": 10, "op": "<", "value": 15, "not": False},
                {"type": "vol_vs_ma", "period": 20, "op": "<=", "value": 0.6, "not": False},
            ],
        },
    },
    {
        "key": "LimitUpShakeoutStrategy",
        "label": "涨停洗盘",
        "short_reason": "涨停后放量洗盘",
        "reason": "昨日涨停；今日放量收阴但未跌破昨收",
        "template": {
            "logic": "AND",
            "conditions": [
                {"type": "prev_limit_up", "not": False},
                {"type": "bearish", "not": False},
                {"type": "volume_ratio", "op": ">=", "value": 2, "not": False},
                {"type": "support_hold", "not": False},
            ],
        },
    },
    {
        "key": "UptrendLimitDownStrategy",
        "label": "上升趋势跌停",
        "short_reason": "上升趋势+放量跌停",
        "reason": "20日均线高于60日均线；今日放量跌停",
        "template": {
            "logic": "AND",
            "conditions": [
                {"type": "ma_spread", "short": 20, "long": 60, "op": ">=", "value": 0, "not": False},
                {"type": "limit_down", "not": False},
                {"type": "vol_vs_ma", "period": 20, "op": ">=", "value": 2, "not": False},
            ],
        },
    },
    {
        "key": "RpsBreakoutStrategy",
        "label": "RPS突破",
        "short_reason": "120日强势+接近前高",
        "reason": "120日涨幅位于全市场前10%；收盘距120日高点不超过10%",
        "template": {
            "logic": "AND",
            "conditions": [
                {"type": "rps", "period": 120, "op": ">=", "value": 90, "not": False},
                {"type": "close_vs_high", "period": 120, "op": ">=", "value": -10, "not": False},
            ],
        },
    },
    {
        "key": "TripleVolumeStrategy",
        "label": "三倍量",
        "short_reason": "三倍量+收阳上涨",
        "reason": "今日成交量达昨日3倍；收阳且收盘高于昨收",
        "template": {
            "logic": "AND",
            "conditions": [
                {"type": "volume_ratio", "op": ">=", "value": 3, "not": False},
                {"type": "bullish", "not": False},
                {"type": "pct_change", "days": 1, "op": ">", "value": 0, "not": False},
            ],
        },
    },
    {
        "key": "VolumeMainForceBullStrategy",
        "label": "倍量主力多头",
        "short_reason": "3倍量+主力净流入+多头排列",
        "reason": "今日成交量达昨日3倍；近5日主力净流入合计大于0；MA5>MA10>MA20>MA60；当日涨幅在0%~10%之间",
        "template": {
            "logic": "AND",
            "conditions": [
                {"type": "volume_ratio", "op": ">=", "value": 3, "not": False},
                {"type": "main_net_inflow", "op": ">", "value": 0, "not": False},
                {"type": "ma_bull_align", "p1": 5, "p2": 10, "p3": 20, "p4": 60, "not": False},
                {"type": "pct_change", "days": 1, "op": ">", "value": 0, "not": False},
                {"type": "pct_change", "days": 1, "op": "<", "value": 10, "not": False},
            ],
        },
    },
    {
        "key": "PrivatePlacementStrategy",
        "label": "定增公告",
        "short_reason": "近期定增",
        "reason": "近期存在定增公告",
        "template": {
            "logic": "AND",
            "conditions": [
                {"type": "private_placement", "not": False},
            ],
        },
    },
]

BUILTIN_KEYS: tuple[str, ...] = tuple(item["key"] for item in _BUILTIN_DEFS)


def _builtin_defaults() -> list[dict[str, Any]]:
    """构造 9 个内置策略的默认策略记录（不改动已保存的自定义策略）。"""
    out: list[dict[str, Any]] = []
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    for item in _BUILTIN_DEFS:
        tpl = item["template"]
        raw = {
            "id": item["key"],
            "name": item["label"],
            "description": item.get("reason", ""),
            "logic": tpl.get("logic", "AND"),
            "conditions": json.loads(json.dumps(tpl["conditions"], ensure_ascii=False)),
            "enabled": True,
        }
        rec = _normalize(raw, keep_id=True)
        rec["created_at"] = now
        rec["updated_at"] = now
        out.append(rec)
    return out


def _seed_builtins(items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """把内置策略排在前面；已有同名 id 的记录保留，自定义策略追加在后面。"""
    defaults = _builtin_defaults()
    existing = {x["id"]: x for x in items if x["id"] in BUILTIN_KEYS}
    custom = [x for x in items if x["id"] not in BUILTIN_KEYS]
    return [existing.get(d["id"], d) for d in defaults] + custom


def restore_builtins() -> dict[str, Any]:
    """把 9 个内置策略重置为默认条件；自定义策略保留。"""
    items = _load_raw()
    custom = [x for x in items if x["id"] not in BUILTIN_KEYS]
    defaults = _builtin_defaults()
    _save_all(defaults + custom)
    return {"restored": len(defaults), "strategies": list_strategies()}


def _decorate(item: dict[str, Any]) -> None:
    item["summary"] = summary_of(item)
    item["key"] = strategy_key(item["id"])
    item["builtin"] = item["id"] in BUILTIN_KEYS


# ── 增删改、导入导出 ──

def save_strategy(payload: dict[str, Any]) -> dict[str, Any]:
    raw_id = str(payload.get("id") or "").strip()
    data = _normalize(payload, keep_id=True)
    items = _load_raw()
    # 名称唯一（排除自身）
    for item in items:
        if item["id"] != (raw_id or data["id"]) and item["name"].lower() == data["name"].lower():
            raise ValueError(f"策略名称「{data['name']}」已存在")
    existing = next((x for x in items if x["id"] == raw_id), None) if raw_id else None
    if existing:
        data["id"] = existing["id"]
        data["created_at"] = existing["created_at"]
        items = [data if x["id"] == existing["id"] else x for x in items]
    else:
        # 新策略不信任客户端传入的 created_at
        data["created_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        # 避免极小概率 id 冲突
        while any(x["id"] == data["id"] for x in items):
            data["id"] = secrets.token_hex(4)
        items.append(data)
    _save_all(items)
    _decorate(data)
    return data


def delete_strategy(strategy_id: str) -> bool:
    items = _load_raw()
    kept = [x for x in items if x["id"] != strategy_id]
    if len(kept) == len(items):
        return False
    _save_all(kept)
    return True


def _unique_name(name: str, used: set[str]) -> str:
    if name.lower() not in used:
        used.add(name.lower())
        return name
    for n in range(1, 100):
        base = f"{name} (导入)" if n == 1 else f"{name} (导入{n})"
        if base.lower() not in used:
            used.add(base.lower())
            return base[:NAME_MAX] if len(base) <= NAME_MAX else base[:NAME_MAX - 1] + str(n)
    return f"{name} (导入)"[:NAME_MAX]


def export_payload(strategy_id: str = "") -> dict[str, Any]:
    items = list_strategies()
    if strategy_id:
        items = [s for s in items if s["id"] == strategy_id]
        if not items:
            raise ValueError("策略不存在")
    clean = [
        {
            "name": s["name"],
            "description": s.get("description", ""),
            "logic": s["logic"],
            "conditions": s["conditions"],
            "enabled": s.get("enabled", True),
        }
        for s in items
    ]
    return {
        "app": "Sequoia-X",
        "kind": "custom_strategies",
        "version": 1,
        "exported_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "strategies": clean,
    }


def parse_import(data: Any) -> list[dict[str, Any]]:
    """接受导出文件整体，或直接的策略 / 策略数组。返回待导入原始字典列表。"""
    if isinstance(data, str):
        try:
            data = json.loads(data)
        except Exception:
            raise ValueError("JSON 解析失败，请检查文件内容") from None
    if isinstance(data, dict) and "strategies" in data:
        items = data.get("strategies")
    elif isinstance(data, dict):
        items = [data]
    elif isinstance(data, list):
        items = data
    else:
        raise ValueError("导入内容格式不正确")
    if not isinstance(items, list) or not items:
        raise ValueError("没有可导入的策略")
    if len(items) > 200:
        raise ValueError("一次最多导入 200 个策略")
    return [x for x in items if isinstance(x, dict)]


def import_strategies(data: Any) -> dict[str, Any]:
    raws = parse_import(data)
    if not raws:
        raise ValueError("没有可导入的策略")
    existing = _load_raw()
    used = {s["name"].lower() for s in existing}
    added: list[dict[str, Any]] = []
    errors: list[str] = []
    existing_ids = {s["id"] for s in existing}
    for idx, raw in enumerate(raws, start=1):
        try:
            clean_raw = {
                "name": raw.get("name"),
                "description": raw.get("description", ""),
                "logic": raw.get("logic", "AND"),
                "conditions": raw.get("conditions"),
                "enabled": raw.get("enabled", True),
            }
            item = _normalize(clean_raw, keep_id=False)
        except ValueError as exc:
            errors.append(f"第 {idx} 个：{exc}")
            continue
        item["name"] = _unique_name(item["name"], used)
        while item["id"] in existing_ids:
            item["id"] = secrets.token_hex(4)
        existing_ids.add(item["id"])
        added.append(item)
    if not added and errors:
        raise ValueError("导入失败：" + "；".join(errors[:3]))
    merged = existing + added
    _save_all(merged)
    for item in added:
        _decorate(item)
    return {"added": len(added), "errors": errors, "items": added}


def meta_for_key(key: str) -> dict[str, Any] | None:
    sid = id_from_key(key)
    if not sid:
        return None
    item = get_strategy(sid)
    if not item:
        return None
    return {
        "key": key,
        "label": item["name"],
        "reason": item.get("description") or item.get("summary") or "满足自定义策略条件",
        "short_reason": item.get("summary") or "满足自定义策略条件",
        "enabled": item.get("enabled", True),
    }


# ── 求值 ──

def _param(cond: dict[str, Any], key: str) -> int:
    meta = CATALOG_MAP[cond["type"]]
    for p in meta.get("params", []):
        if p["key"] == key:
            return int(cond.get(key, p["default"]))
    return 0


def _bars_needed(cond: dict[str, Any]) -> int:
    t = cond["type"]
    if t == "pct_change":
        return _param(cond, "days") + 1
    if t in ("price",):
        return 1
    if t in ("vol_vs_ma", "amount_ratio", "close_vs_high", "close_vs_low"):
        return _param(cond, "period") + 1
    if t == "close_vs_ma":
        return _param(cond, "period")
    if t == "range_pct":
        return _param(cond, "period")
    if t == "ma_spread":
        return max(_param(cond, "short"), _param(cond, "long"))
    if t == "ma_golden_cross":
        return max(_param(cond, "short"), _param(cond, "long")) + 1
    if t == "prev_limit_up":
        return 3
    if t == "rps":
        return _param(cond, "period") + 1
    if t == "private_placement":
        return 1
    if t == "ma_bull_align":
        return max(_param(cond, "p1"), _param(cond, "p2"), _param(cond, "p3"), _param(cond, "p4"))
    if t == "main_net_inflow":
        return 1
    return 2


def strategy_bars_needed(strategy: dict[str, Any]) -> int:
    return max((_bars_needed(c) for c in strategy["conditions"]), default=2)


def _limit_pct(symbol: str) -> float:
    if symbol.startswith(("300", "301", "688", "689")):
        return 19.5
    if symbol.startswith(("4", "8", "92")):
        return 29.5
    return 9.5


def _indicator(cond: dict[str, Any], symbol: str, o, h, l, c, v, amt, ctx: dict[str, Any] | None = None) -> float | None:
    t = cond["type"]
    n = len(c)
    if n < _bars_needed(cond):
        return None
    if t == "rps":
        period = _param(cond, "period")
        return (ctx or {}).get("rps", {}).get(period, {}).get(symbol)
    if t == "pct_change":
        days = _param(cond, "days")
        base = float(c[-1 - days])
        if base <= 0:
            return None
        return (float(c[-1]) / base - 1.0) * 100.0
    if t == "price":
        return float(c[-1])
    if t == "candle_body":
        if float(o[-1]) <= 0:
            return None
        return (float(c[-1]) / float(o[-1]) - 1.0) * 100.0
    if t == "open_pct":
        pc = float(c[-2])
        return (float(o[-1]) / pc - 1.0) * 100.0 if pc > 0 else None
    if t == "amplitude":
        pc = float(c[-2])
        return (float(h[-1]) - float(l[-1])) / pc * 100.0 if pc > 0 else None
    if t == "volume_ratio":
        pv = float(v[-2])
        return float(v[-1]) / pv if pv > 0 else None
    if t == "vol_vs_ma":
        period = _param(cond, "period")
        base = float(np.mean(v[-period - 1:-1]))
        return float(v[-1]) / base if base > 0 else None
    if t == "amount_ratio":
        period = _param(cond, "period")
        base = float(np.mean(amt[-period - 1:-1]))
        return float(amt[-1]) / base if base > 0 else None
    if t == "turnover_yi":
        return float(amt[-1]) / 1e8
    if t == "close_vs_ma":
        period = _param(cond, "period")
        ma = float(np.mean(c[-period:]))
        return (float(c[-1]) / ma - 1.0) * 100.0 if ma > 0 else None
    if t == "ma_spread":
        s = max(_param(cond, "short"), 1)
        lg = max(_param(cond, "long"), 1)
        ma_s = float(np.mean(c[-s:]))
        ma_l = float(np.mean(c[-lg:]))
        return (ma_s / ma_l - 1.0) * 100.0 if ma_l > 0 else None
    if t == "close_vs_high":
        period = _param(cond, "period")
        hi = float(np.max(h[-period - 1:-1]))
        return (float(c[-1]) / hi - 1.0) * 100.0 if hi > 0 else None
    if t == "close_vs_low":
        period = _param(cond, "period")
        lo = float(np.min(l[-period - 1:-1]))
        return (float(c[-1]) / lo - 1.0) * 100.0 if lo > 0 else None
    if t == "range_pct":
        period = _param(cond, "period")
        lo = float(np.min(l[-period:]))
        hi = float(np.max(h[-period:]))
        return (hi - lo) / lo * 100.0 if lo > 0 else None
    if t == "main_net_inflow":
        val = ((ctx or {}).get("main_net") or {}).get(symbol)
        return None if val is None else float(val)
    return None


def _pattern(cond: dict[str, Any], symbol: str, o, h, l, c, v, amt, ctx: dict[str, Any] | None = None) -> bool | None:
    t = cond["type"]
    n = len(c)
    if n < _bars_needed(cond):
        return None
    if t == "private_placement":
        return symbol in set((ctx or {}).get("pp_symbols") or ())
    if t == "limit_up":
        pc = float(c[-2])
        if pc <= 0:
            return None
        return float(c[-1]) >= pc * (1.0 + _limit_pct(symbol) / 100.0) - 1e-6
    if t == "limit_down":
        pc = float(c[-2])
        if pc <= 0:
            return None
        return float(c[-1]) <= pc * (1.0 - _limit_pct(symbol) / 100.0) + 1e-6
    if t == "prev_limit_up":
        pc = float(c[-3])
        if pc <= 0:
            return None
        return float(c[-2]) >= pc * (1.0 + _limit_pct(symbol) / 100.0) - 1e-6
    if t == "bullish":
        return float(c[-1]) > float(o[-1])
    if t == "bearish":
        return float(c[-1]) < float(o[-1])
    if t == "gap_up":
        return float(o[-1]) > float(c[-2])
    if t == "support_hold":
        return float(l[-1]) >= float(c[-2])
    if t == "ma_golden_cross":
        s = max(_param(cond, "short"), 1)
        lg = max(_param(cond, "long"), 1)
        prev_s = float(np.mean(c[-s - 1:-1]))
        prev_l = float(np.mean(c[-lg - 1:-1]))
        cur_s = float(np.mean(c[-s:]))
        cur_l = float(np.mean(c[-lg:]))
        return prev_s < prev_l and cur_s > cur_l
    if t == "ma_bull_align":
        periods = [_param(cond, k) for k in ("p1", "p2", "p3", "p4")]
        mas = [float(np.mean(c[-p:])) for p in periods]
        return mas[0] > mas[1] > mas[2] > mas[3]
    return None


def _cond_ok(cond: dict[str, Any], symbol: str, o, h, l, c, v, amt, ctx: dict[str, Any] | None = None) -> bool:
    meta = CATALOG_MAP[cond["type"]]
    if meta["kind"] == "numeric":
        val = _indicator(cond, symbol, o, h, l, c, v, amt, ctx)
        if val is None or not math.isfinite(val):
            return False
        ok = bool(_OP_MAP[cond.get("op", ">=")](val, float(cond.get("value", 0))))
    else:
        ok = _pattern(cond, symbol, o, h, l, c, v, amt, ctx)
        if ok is None:
            return False
    return (not ok) if cond.get("not") else ok


def _eval_condition_list(
    conds: list[dict[str, Any]], symbol: str, o, h, l, c, v, amt, ctx: dict[str, Any] | None = None
) -> list[bool]:
    return [_cond_ok(cond, symbol, o, h, l, c, v, amt, ctx) for cond in conds]


def _load_window(db_path: str, max_bars: int) -> tuple[pd.DataFrame, str]:
    import sqlite3 as _sqlite

    with _sqlite.connect(db_path) as conn:
        dates = [
            r[0]
            for r in conn.execute(
                "SELECT DISTINCT date FROM stock_daily ORDER BY date DESC LIMIT ?", (max_bars,)
            ).fetchall()
        ]
        if not dates:
            return pd.DataFrame(), ""
        latest = dates[0]
        min_date = dates[-1]
        df = pd.read_sql(
            "SELECT symbol, date, open, high, low, close, volume, turnover FROM stock_daily "
            "WHERE date >= ? ORDER BY symbol, date",
            conn,
            params=(min_date,),
        )
    for col in ("open", "high", "low", "close", "volume", "turnover"):
        df[col] = pd.to_numeric(df[col], errors="coerce")
    df = df.dropna(subset=["open", "high", "low", "close"])
    return df, latest


def evaluate_strategies(
    definitions: list[dict[str, Any]],
    db_path: str | None = None,
    extra_rows: list[dict[str, Any]] | None = None,
    latest_date: str | None = None,
) -> dict[str, Any]:
    """一次载入数据，批量求值多个自定义策略。

    返回 {"latest_date": str, "symbols": int, "results": {key: {"symbols": [...], "elapsed": float, "error": str}}}
    估值只使用窗口内的最新交易日数据，且要求个股最新 K 线日期等于全市场最新交易日。

    extra_rows / latest_date 供「盘中预选」使用：把实时快照构造的当日临时 K 线追加进窗口，
    不写入数据库；只有带临时 K 线的个股会参与求值。
    """
    if not definitions:
        return {"latest_date": "", "symbols": 0, "results": {}}
    db = str(db_path or paths.db_path())
    max_bars = max(strategy_bars_needed(d) for d in definitions)
    # 窗口边界额外留一根，避免 pct_change 等按日期窗口截断
    max_bars = max(3, min(255, max_bars + 1))
    t0 = time.time()
    df, latest = _load_window(db, max_bars)
    if extra_rows:
        extra = pd.DataFrame(extra_rows)
        if not extra.empty:
            for col in ("open", "high", "low", "close", "volume", "turnover"):
                if col in extra.columns:
                    extra[col] = pd.to_numeric(extra[col], errors="coerce")
            extra = extra.dropna(subset=["open", "high", "low", "close"])
            if not extra.empty:
                extra = extra[extra["date"] > latest] if latest else extra
                if not extra.empty:
                    df = pd.concat([df, extra], ignore_index=True)
                    df = df.sort_values(["symbol", "date"]).reset_index(drop=True)
                    latest = str(latest_date or extra["date"].max())
    results: dict[str, Any] = {
        strategy_key(d["id"]): {"symbols": [], "elapsed": 0.0, "error": ""} for d in definitions
    }
    if df.empty or not latest:
        return {"latest_date": latest, "symbols": 0, "results": results, "load_elapsed": round(time.time() - t0, 2)}

    # 横截面指标 / 事件类指标的前置数据：一次性算好供所有策略共用
    all_conds = [c for d in definitions for c in d.get("conditions", [])]
    ctx: dict[str, Any] = {"rps": {}, "pp_symbols": set(), "main_net": {}}
    fund_error = ""
    fund_keys = {
        strategy_key(d["id"])
        for d in definitions
        if any(c.get("type") == "main_net_inflow" for c in d.get("conditions", []))
    }
    if fund_keys:
        try:
            from sequoia_x.app import fundflow

            flow_map = fundflow.fetch_main_net_flow()
            ctx["main_net"] = {
                k: v.get("d5") for k, v in flow_map.items() if v.get("d5") is not None
            }
        except Exception as exc:  # noqa: BLE001
            msg = str(exc)
            fund_error = msg if msg.startswith("主力资金") else f"主力资金数据获取失败：{msg}"
            ctx["main_net"] = {}
    rps_periods = sorted({int(c.get("period", 120)) for c in all_conds if c.get("type") == "rps"})
    if rps_periods:
        max_period = max(rps_periods)
        closes_map: dict[str, np.ndarray] = {}
        for symbol, sub in df.groupby("symbol", sort=False):
            if str(sub["date"].iloc[-1]) != latest:
                continue
            closes = sub["close"].to_numpy(dtype=float)
            if len(closes) > max_period:
                closes_map[str(symbol)] = closes
        for period in rps_periods:
            pcts: dict[str, float] = {}
            for symbol, closes in closes_map.items():
                base = float(closes[-1 - period])
                if base > 0:
                    pcts[symbol] = float(closes[-1]) / base - 1.0
            if pcts:
                rank = pd.Series(pcts).rank(pct=True) * 100.0
                ctx["rps"][period] = {str(k): float(v) for k, v in rank.items()}
    if any(c.get("type") == "private_placement" for c in all_conds):
        try:
            from sequoia_x.strategy.private_placement import PrivatePlacementStrategy

            ctx["pp_symbols"] = set(PrivatePlacementStrategy(None, None).run() or [])
        except Exception:
            ctx["pp_symbols"] = set()

    defs = []
    for d in definitions:
        key = strategy_key(d["id"])
        timer = time.time()
        defs.append((key, d, d.get("logic", "AND"), d["conditions"], timer))

    timers = {key: 0.0 for key, *_ in defs}
    matched: dict[str, list[str]] = {key: [] for key, *_ in defs}
    symbol_count = 0
    for symbol, sub in df.groupby("symbol", sort=True):
        if str(sub["date"].iloc[-1]) != latest:
            continue
        symbol_count += 1
        o = sub["open"].to_numpy(dtype=float)
        h = sub["high"].to_numpy(dtype=float)
        l = sub["low"].to_numpy(dtype=float)
        c = sub["close"].to_numpy(dtype=float)
        v = sub["volume"].to_numpy(dtype=float)
        amt = sub["turnover"].to_numpy(dtype=float)
        if len(c) == 0:
            continue
        for key, d, logic, conds, _ in defs:
            st = time.time()
            try:
                vals = _eval_condition_list(conds, str(symbol), o, h, l, c, v, amt, ctx)
                ok = all(vals) if logic == "AND" else any(vals)
            except Exception:
                ok = False
            timers[key] += time.time() - st
            if ok:
                matched[key].append(str(symbol))

    for key, d, logic, conds, _ in defs:
        results[key] = {
            "symbols": [] if (key in fund_keys and fund_error) else matched[key],
            "elapsed": round(timers.get(key, 0.0), 2),
            "error": fund_error if key in fund_keys else "",
        }
    return {
        "latest_date": latest,
        "symbols": symbol_count,
        "results": results,
        "load_elapsed": round(time.time() - t0, 2),
    }


def evaluate_draft(payload: dict[str, Any], db_path: str | None = None) -> dict[str, Any]:
    """校验并试跑单个草稿策略，不落盘。"""
    draft = _normalize(payload, keep_id=False)
    out = evaluate_strategies([draft], db_path=db_path)
    key = strategy_key(draft["id"])
    res = out["results"].get(key, {"symbols": [], "elapsed": 0.0})
    return {
        "key": key,
        "summary": summary_of(draft),
        "latest_date": out["latest_date"],
        "symbols_total": out["symbols"],
        "count": len(res["symbols"]),
        "symbols": res["symbols"],
        "elapsed_sec": round(out.get("load_elapsed", 0.0) + res.get("elapsed", 0.0), 2),
    }
