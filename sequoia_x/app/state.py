"""本地状态存储：配置（webhook、自动推送）与选股运行记录（sqlite）。"""

from __future__ import annotations

import json
import os
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Any

from sequoia_x.app import paths

_STATE_SCHEMA = """
CREATE TABLE IF NOT EXISTS runs (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    data_date     TEXT NOT NULL,
    created_at    TEXT NOT NULL,
    duration_sec  REAL DEFAULT 0,
    total_matches INTEGER DEFAULT 0,
    unique_count  INTEGER DEFAULT 0,
    pushed        INTEGER DEFAULT 0,
    push_cards    INTEGER DEFAULT 0,
    push_at       TEXT,
    meta          TEXT DEFAULT '{}'
);
CREATE TABLE IF NOT EXISTS run_items (
    run_id   INTEGER NOT NULL,
    strategy TEXT NOT NULL,
    symbol   TEXT NOT NULL,
    name     TEXT DEFAULT '',
    PRIMARY KEY (run_id, strategy, symbol)
);
CREATE INDEX IF NOT EXISTS idx_run_items_symbol ON run_items(run_id, symbol);
CREATE TABLE IF NOT EXISTS kv (
    key   TEXT PRIMARY KEY,
    value TEXT
);
"""


# ── 配置 ──

def _default_config() -> dict[str, Any]:
    return {"webhook": "", "auto_push": True}


def load_config() -> dict[str, Any]:
    """读取配置；缺失 webhook 时尝试从环境变量导入。不写日志、不打印 webhook。"""
    cfg = _default_config()
    path = paths.config_path()
    if path.exists():
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                cfg.update({k: data[k] for k in ("webhook", "auto_push") if k in data})
        except Exception:
            pass
    if not cfg["webhook"]:
        env_hook = os.environ.get("FEISHU_WEBHOOK_URL", "").strip()
        if env_hook:
            cfg["webhook"] = env_hook
            save_config(cfg)
    return cfg


def save_config(cfg: dict[str, Any]) -> None:
    path = paths.config_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8")
    try:
        os.chmod(tmp, 0o600)
    except OSError:
        pass
    tmp.replace(path)


def update_webhook(webhook: str) -> None:
    cfg = load_config()
    cfg["webhook"] = webhook.strip()
    save_config(cfg)


# ── 运行记录 ──

def _connect() -> sqlite3.Connection:
    conn = sqlite3.connect(paths.state_db_path(), timeout=30)
    conn.execute("PRAGMA journal_mode=WAL")
    conn.executescript(_STATE_SCHEMA)
    return conn


def save_run(
    data_date: str,
    counts: dict[str, list[str]],
    names: dict[str, str],
    duration_sec: float,
    meta: dict[str, Any] | None = None,
) -> int:
    """保存一次选股结果，返回 run_id。"""
    total = sum(len(v) for v in counts.values())
    unique = len({s for v in counts.values() for s in v})
    created = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with _connect() as conn:
        cur = conn.execute(
            "INSERT INTO runs (data_date, created_at, duration_sec, total_matches, unique_count, meta) "
            "VALUES (?,?,?,?,?,?)",
            (data_date, created, round(duration_sec, 1), total, unique, json.dumps(meta or {}, ensure_ascii=False)),
        )
        run_id = int(cur.lastrowid)
        rows = []
        for strategy, symbols in counts.items():
            for sym in symbols:
                rows.append((run_id, strategy, sym, names.get(sym, "")))
        conn.executemany(
            "INSERT OR IGNORE INTO run_items (run_id, strategy, symbol, name) VALUES (?,?,?,?)", rows
        )
        conn.commit()
    return run_id


def mark_pushed(run_id: int, cards: int) -> None:
    with _connect() as conn:
        conn.execute(
            "UPDATE runs SET pushed=1, push_cards=?, push_at=? WHERE id=?",
            (cards, datetime.now().strftime("%Y-%m-%d %H:%M:%S"), run_id),
        )
        conn.commit()


def list_runs(limit: int = 100) -> list[dict[str, Any]]:
    with _connect() as conn:
        rows = conn.execute(
            "SELECT id, data_date, created_at, duration_sec, total_matches, unique_count, pushed, push_cards, push_at, meta "
            "FROM runs ORDER BY id DESC LIMIT ?",
            (limit,),
        ).fetchall()
    out = []
    for r in rows:
        try:
            meta = json.loads(r[9] or "{}")
        except Exception:
            meta = {}
        counts = meta.get("counts", {})
        out.append(
            {
                "id": r[0],
                "data_date": r[1],
                "created_at": r[2],
                "duration_sec": r[3],
                "total_matches": r[4],
                "unique_count": r[5],
                "pushed": bool(r[6]),
                "push_cards": r[7],
                "push_at": r[8],
                "counts": counts,
            }
        )
    return out


def get_run(run_id: int) -> dict[str, Any] | None:
    with _connect() as conn:
        row = conn.execute(
            "SELECT id, data_date, created_at, duration_sec, total_matches, unique_count, pushed, push_cards, push_at, meta "
            "FROM runs WHERE id=?",
            (run_id,),
        ).fetchone()
        if not row:
            return None
        items = conn.execute(
            "SELECT strategy, symbol, name FROM run_items WHERE run_id=? ORDER BY strategy, symbol",
            (run_id,),
        ).fetchall()
    try:
        meta = json.loads(row[9] or "{}")
    except Exception:
        meta = {}
    counts: dict[str, list[str]] = {}
    names: dict[str, str] = {}
    for strategy, symbol, name in items:
        counts.setdefault(strategy, []).append(symbol)
        if name:
            names[symbol] = name
    return {
        "id": row[0],
        "data_date": row[1],
        "created_at": row[2],
        "duration_sec": row[3],
        "total_matches": row[4],
        "unique_count": row[5],
        "pushed": bool(row[6]),
        "push_cards": row[7],
        "push_at": row[8],
        "counts": counts,
        "names": names,
        "meta": meta,
    }


# ── KV 缓存 ──

def kv_get(key: str) -> str | None:
    with _connect() as conn:
        row = conn.execute("SELECT value FROM kv WHERE key=?", (key,)).fetchone()
    return row[0] if row else None


def kv_set(key: str, value: str) -> None:
    with _connect() as conn:
        conn.execute(
            "INSERT INTO kv (key, value) VALUES (?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
            (key, value),
        )
        conn.commit()
