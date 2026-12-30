"""内置数据更新：Baostock 优先，失败自动切换新浪源（历史日线 / 收盘快照 / 分钟线兜底）。

设计原则（与人工补数流程一致）：
- 以数据库已有最新日期为起点，按交易日顺序补齐到最近一个已收盘交易日；
- 新浪历史日线 hfq 按「库内该股前收 / 新浪同日 hfq 收盘」缩放 OHLC；
- 新浪收盘快照按「库内该股前收 / 快照昨收」缩放 OHLC，并校验未复权真实涨跌幅；
- 快照/历史都缺失的个股（如 689009 这类 CDR），用新浪分钟线聚合日 K 补齐；
- 每个交易日写入后校验覆盖率（>= 上一交易日只数的 95%）、OHLC 合法性；
- 绝不清空已有数据，全部使用 INSERT OR REPLACE。
"""

from __future__ import annotations

import csv
import re
import sqlite3
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, time as dtime, timedelta
from pathlib import Path
from typing import Any, Callable

from sequoia_x.app import paths

Emit = Callable[..., None]
Progress = Callable[[int, str], None]


def _noop(*_args: Any, **_kwargs: Any) -> None:
    return None


def _emit_fn(emit: Emit | None) -> Emit:
    return emit or _noop


def _progress_fn(progress: Progress | None) -> Progress:
    return progress or _noop


def _sina_prefix(symbol: str) -> str:
    return ("sh" if symbol.startswith(("6", "9")) else "sz") + symbol


def _connect(db: str | Path) -> sqlite3.Connection:
    conn = sqlite3.connect(str(db), timeout=60)
    conn.execute("PRAGMA journal_mode=WAL")
    return conn


# ── 交易日与日期 ──

CLOSE_READY_TIME = dtime(15, 2)


def latest_completed_target(now: datetime) -> date:
    """最近一个已收盘的（猜测）交易日：工作日 15:02 后取当天，否则取前一个工作日。"""
    if now.weekday() < 5 and now.time() >= CLOSE_READY_TIME:
        return now.date()
    d = now.date() - timedelta(days=1)
    while d.weekday() >= 5:
        d -= timedelta(days=1)
    return d


def _spot_allowed(now: datetime) -> bool:
    """快照是否可信地代表某个完整交易日收盘：周末 / 工作日 15:02 后 / 工作日 9:15 前。"""
    if now.weekday() >= 5:
        return True
    t = now.time()
    return t >= CLOSE_READY_TIME or t < dtime(9, 15)


_CAL_CACHE: dict[str, Any] = {"dates": None, "max": None, "tried": False}


def _ak_fn(ak: Any, *names: str) -> Callable[..., Any] | None:
    """兼容 akshare 新旧接口名：1.20 起部分函数改名（如 stock_zh_a_spot → stock_zh_a_spot_sina）。"""
    for name in names:
        fn = getattr(ak, name, None)
        if callable(fn):
            return fn
    return None


def _ak_history_daily(ak: Any, symbol: str, start_date: str, end_date: str, adjust: str) -> Any:
    fn = getattr(ak, "stock_zh_a_daily", None)
    if callable(fn):
        return fn(symbol=symbol, start_date=start_date, end_date=end_date, adjust=adjust)
    fn = getattr(ak, "stock_zh_a_hist_sina", None)
    if callable(fn):
        return fn(
            symbol=symbol,
            period="daily",
            start_date=start_date,
            end_date=end_date,
            adjust=adjust,
        )
    raise AttributeError("akshare 缺少历史日线接口（stock_zh_a_daily / stock_zh_a_hist_sina）")


def _ak_minute(ak: Any, symbol: str, period: str = "1", adjust: str = "") -> Any:
    fn = _ak_fn(ak, "stock_zh_a_minute", "stock_zh_a_hist_min_sina")
    if fn is None:
        raise AttributeError("akshare 缺少分钟线接口（stock_zh_a_minute / stock_zh_a_hist_min_sina）")
    return fn(symbol=symbol, period=period, adjust=adjust)


def _ak_spot(ak: Any) -> Any:
    fn = _ak_fn(ak, "stock_zh_a_spot", "stock_zh_a_spot_sina")
    if fn is None:
        raise AttributeError("akshare 缺少收盘快照接口（stock_zh_a_spot / stock_zh_a_spot_sina）")
    return fn()


def _ak_trade_calendar(ak: Any) -> Any:
    fn = _ak_fn(ak, "tool_trade_date_hist_sina", "calendar_trade_date_hist_sina")
    if fn is None:
        raise AttributeError(
            "akshare 缺少交易日历接口（tool_trade_date_hist_sina / calendar_trade_date_hist_sina）"
        )
    return fn()


def _trade_calendar() -> tuple[set[str] | None, str | None]:
    """新浪交易日历（每年更新，含未来日期）；失败返回 (None, None) 并降级。"""
    if not _CAL_CACHE["tried"]:
        _CAL_CACHE["tried"] = True
        try:
            import akshare as ak
            import pandas as pd

            cal = _ak_trade_calendar(ak)
            dates = set(pd.to_datetime(cal["trade_date"]).dt.strftime("%Y-%m-%d"))
            _CAL_CACHE["dates"] = dates
            _CAL_CACHE["max"] = max(dates) if dates else None
        except Exception:
            _CAL_CACHE["dates"] = None
            _CAL_CACHE["max"] = None
    return _CAL_CACHE["dates"], _CAL_CACHE["max"]


def _probe_history_trading_day(target: str) -> bool | None:
    """用贵州茅台历史日线判断是否交易日；接口异常返回 None。"""
    try:
        import akshare as ak
        import pandas as pd

        compact = target.replace("-", "")
        df = _ak_history_daily(
            ak, symbol="sh600519", start_date=compact, end_date=compact, adjust=""
        )
        if df is None or df.empty:
            return False
        return bool((pd.to_datetime(df["date"]).dt.strftime("%Y-%m-%d") == target).any())
    except Exception:
        return None


def _is_trading_day(target: str) -> bool:
    """判断 target 是否为 A 股交易日。

    优先用新浪交易日历（准确且含节假日）；超出日历覆盖范围时：
    - 周末 → 非交易日；
    - 过去日期 → 用历史日线探测；
    - 今天（收盘后历史接口可能尚未发布）→ 视为交易日，由快照成交量比对把关。
    """
    cal, cal_max = _trade_calendar()
    if cal is not None:
        if target in cal:
            return True
        if cal_max is not None and target <= cal_max:
            return False

    d = date.fromisoformat(target)
    if d.weekday() >= 5:
        return False
    if target >= date.today().strftime("%Y-%m-%d"):
        return True
    probe = _probe_history_trading_day(target)
    if probe is not None:
        return probe
    return True


# ── 数据库读取辅助 ──

def _db_max_date(db: str | Path) -> str | None:
    with _connect(db) as conn:
        row = conn.execute("SELECT MAX(date) FROM stock_daily").fetchone()
    return row[0] if row and row[0] else None


def _day_count(db: str | Path, target: str) -> int:
    with _connect(db) as conn:
        row = conn.execute(
            "SELECT COUNT(*) FROM stock_daily WHERE date = ?", (target,)
        ).fetchone()
    return int(row[0]) if row else 0


def _prev_day_count(db: str | Path, target: str) -> int:
    with _connect(db) as conn:
        row = conn.execute(
            "SELECT COUNT(*) FROM stock_daily WHERE date = "
            "(SELECT MAX(date) FROM stock_daily WHERE date < ?)",
            (target,),
        ).fetchone()
    return int(row[0]) if row else 0


def _missing_symbols(db: str | Path, target: str) -> list[str]:
    with _connect(db) as conn:
        rows = conn.execute(
            "SELECT symbol FROM stock_daily GROUP BY symbol HAVING MAX(date) < ?",
            (target,),
        ).fetchall()
    return [r[0] for r in rows]


def _last_close_map(db: str | Path, target: str) -> dict[str, tuple[str, float]]:
    """每只股票在 target 之前各自最后一个交易日与收盘价。"""
    with _connect(db) as conn:
        rows = conn.execute(
            "SELECT d.symbol, d.date, d.close FROM stock_daily d "
            "JOIN (SELECT symbol, MAX(date) md FROM stock_daily "
            "      WHERE date < ? GROUP BY symbol) m "
            "ON d.symbol = m.symbol AND d.date = m.md",
            (target,),
        ).fetchall()
    return {r[0]: (r[1], float(r[2])) for r in rows if r[2]}


def _prev_close_map(db: str | Path, target: str) -> dict[str, float]:
    """target 的前一数据日（整表口径）各股收盘价。"""
    with _connect(db) as conn:
        rows = conn.execute(
            "SELECT symbol, close FROM stock_daily WHERE date = ("
            "  SELECT MAX(date) FROM stock_daily WHERE date < ?)",
            (target,),
        ).fetchall()
    return {r[0]: float(r[1]) for r in rows if r[1]}


def _write_rows(db: str | Path, rows: list[list]) -> int:
    if not rows:
        return 0
    with _connect(db) as conn:
        conn.executemany(
            "INSERT OR REPLACE INTO stock_daily "
            "(symbol,date,open,high,low,close,volume,turnover) VALUES (?,?,?,?,?,?,?,?)",
            rows,
        )
        conn.commit()
    return len(rows)


def _delete_date_rows(db: str | Path, target: str) -> int:
    """删除某个日期的全部行（仅用于清理不完整的目标日，绝不动其它日期）。"""
    with _connect(db) as conn:
        cur = conn.execute("DELETE FROM stock_daily WHERE date = ?", (target,))
        conn.commit()
        return int(cur.rowcount or 0)


# ── Baostock ──

def probe_baostock() -> tuple[bool, str, str]:
    """探测 Baostock 是否可登录，返回 (可用, 错误码, 错误信息)。"""
    try:
        import baostock as bs

        lg = bs.login()
        ok = lg.error_code == "0"
        code, msg = str(lg.error_code), str(lg.error_msg)
        try:
            bs.logout()
        except Exception:
            pass
        return ok, code, msg
    except Exception as exc:  # pragma: no cover
        return False, "EXC", str(exc)

def _baostock_ready(target: str) -> bool:
    """预检 Baostock 是否已发布 target 当日数据（通常 17:30 后），避免盘后刚收盘时白跑全市场。"""
    try:
        import baostock as bs

        lg = bs.login()
        if lg.error_code != "0":
            return False
        try:
            probes = ["sh.600519", "sz.000001", "sz.300750", "sh.601318", "sz.000858"]
            hit = 0
            for code in probes:
                rs = bs.query_history_k_data_plus(
                    code, "date,volume", start_date=target, end_date=target, frequency="d", adjustflag="1"
                )
                if rs.error_code == "0":
                    while rs.next():
                        row = rs.get_row_data()
                        try:
                            if len(row) >= 2 and row[0] == target and float(row[1] or 0) > 0:
                                hit += 1
                        except (TypeError, ValueError):
                            pass
            return hit >= 3
        finally:
            try:
                bs.logout()
            except Exception:
                pass
    except Exception:
        return False



# ── 新浪历史日线（hfq）──

def _fetch_history_one(args: tuple) -> tuple[str, list | None, str | None]:
    import akshare as ak
    import pandas as pd

    symbol, target, prev_date, prev_close, min_ratio, max_ratio = args
    for attempt in range(2):
        try:
            df = _ak_history_daily(
                ak,
                symbol=_sina_prefix(symbol),
                start_date=prev_date.replace("-", ""),
                end_date=target.replace("-", ""),
                adjust="hfq",
            )
            if df is None or df.empty:
                return symbol, None, "empty"
            df = df.copy()
            df["date"] = pd.to_datetime(df["date"]).dt.strftime("%Y-%m-%d")
            base = df[df["date"] == prev_date]
            tgt = df[df["date"] == target]
            if base.empty or tgt.empty:
                return symbol, None, "no_target_row"
            ratio = prev_close / float(base["close"].iloc[0])
            r = tgt.iloc[0]
            if not (min_ratio <= ratio <= max_ratio):
                return symbol, None, "ratio_out_of_range"
            o, h, l, cl = (float(r[k]) * ratio for k in ("open", "high", "low", "close"))
            vol, amt = float(r["volume"]), float(r["amount"])
            if not (cl > 0 and vol > 0 and amt > 0):
                return symbol, None, "zero_value"
            if not (0.7 <= cl / prev_close <= 1.4):
                return symbol, None, "close_jump"
            if not (0 < l <= min(o, cl) and h >= max(o, cl)):
                return symbol, None, "bad_ohlc"
            return symbol, [symbol, target, o, h, l, cl, vol, amt], None
        except Exception as exc:
            if attempt == 1:
                return symbol, None, f"error:{type(exc).__name__}"
            time.sleep(1.5)
    return symbol, None, "unknown"


def _history_fill(
    db: str | Path,
    target: str,
    emit: Emit,
    progress: Progress,
    workers: int = 4,
    batch: int = 600,
    min_ratio: float = 0.02,
    max_ratio: float = 20.0,
) -> tuple[int, int]:
    """新浪历史日线补齐 target。返回 (成功数, 失败数)。"""
    prev = _last_close_map(db, target)
    syms = [s for s in _missing_symbols(db, target) if s in prev]
    total = len(syms)
    if not syms:
        progress(100, "无缺失股票")
        return 0, 0

    emit(f"新浪历史日线：待补 {total} 只，分 {(total + batch - 1) // batch} 批，{workers} 线程")
    ok = bad = 0
    reasons: dict[str, int] = {}
    for i in range(0, total, batch):
        chunk = syms[i : i + batch]
        tasks = [(s, target, prev[s][0], prev[s][1], min_ratio, max_ratio) for s in chunk]
        with ThreadPoolExecutor(max_workers=min(workers, len(tasks))) as pool:
            results = list(pool.map(_fetch_history_one, tasks))
        rows = []
        for sym, row, why in results:
            if row is not None:
                rows.append(row)
                ok += 1
            else:
                bad += 1
                key = str(why)
                reasons[key] = reasons.get(key, 0) + 1
        _write_rows(db, rows)
        pct = int(min(99, 5 + 93 * min(1.0, (i + len(chunk)) / total)))
        progress(pct, f"历史日线补齐 {i + len(chunk)}/{total}")
        emit(
            f"批次 {i // batch + 1}/{(total + batch - 1) // batch}：成功 {len(rows)}/{len(chunk)}，累计成功 {ok}",
            "info",
        )
        if i + batch < total:
            time.sleep(4)
    emit(f"历史日线完成：成功 {ok}，失败 {bad}，失败原因 {reasons}", "info")
    return ok, bad


# ── 新浪收盘快照 ──

_SINA_SPOT_URL = "http://vip.stock.finance.sina.com.cn/quotes_service/api/json_v2.php/Market_Center.getHQNodeData"
_SINA_SPOT_COUNT_URL = (
    "http://vip.stock.finance.sina.com.cn/quotes_service/api/json_v2.php/"
    "Market_Center.getHQNodeStockCount?node=hs_a"
)
_SINA_SPOT_PARAMS = {
    "num": "80",
    "sort": "symbol",
    "asc": "1",
    "node": "hs_a",
    "symbol": "",
    "_s_r_a": "page",
}
_SINA_SPOT_FIELDS = [
    ("code", "代码"),
    ("name", "名称"),
    ("trade", "最新价"),
    ("pricechange", "涨跌额"),
    ("changepercent", "涨跌幅"),
    ("buy", "买入"),
    ("sell", "卖出"),
    ("settlement", "昨收"),
    ("open", "今开"),
    ("high", "最高"),
    ("low", "最低"),
    ("volume", "成交量"),
    ("amount", "成交额"),
    ("ticktime", "时间戳"),
]
_SINA_SPOT_NUMERIC = {
    "最新价", "涨跌额", "涨跌幅", "买入", "卖出", "昨收",
    "今开", "最高", "最低", "成交量", "成交额",
}


def _sina_spot_to_frame(rows: list[dict[str, Any]]) -> Any:
    """把新浪原始快照记录转成与 akshare.stock_zh_a_spot 对齐的 DataFrame。"""
    import pandas as pd

    records = []
    for raw in rows:
        if not isinstance(raw, dict):
            continue
        rec: dict[str, Any] = {}
        for src, dst in _SINA_SPOT_FIELDS:
            value = raw.get(src)
            if dst in _SINA_SPOT_NUMERIC:
                try:
                    rec[dst] = float(value)
                except (TypeError, ValueError):
                    rec[dst] = None
            else:
                rec[dst] = str(value).strip() if value is not None else ""
        if len(rec.get("代码", "")) == 6:
            records.append(rec)
    df = pd.DataFrame(records, columns=[dst for _, dst in _SINA_SPOT_FIELDS])
    return df


def _fetch_spot_sina_fast(timeout: float = 6.0, workers: int = 8) -> Any:
    """并发分页抓取新浪全市场快照（约 4 秒），避免 akshare 串行 70 页的 20 多秒耗时。"""
    import requests

    local = threading.local()

    def sess() -> Any:
        s = getattr(local, "sess", None)
        if s is None:
            s = requests.Session()
            s.headers.update(
                {
                    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36",
                    "Referer": "https://vip.stock.finance.sina.com.cn/mkt/",
                }
            )
            local.sess = s
        return s

    resp = sess().get(_SINA_SPOT_COUNT_URL, timeout=timeout)
    resp.raise_for_status()
    nums = re.findall(r"\d+", resp.text or "")
    if not nums:
        raise RuntimeError("新浪快照总数获取失败")
    total = int(nums[0])
    if total <= 0:
        raise RuntimeError("新浪快照总数为 0")
    page_count = max(1, (total + 79) // 80)

    def fetch(page: int) -> list[dict[str, Any]]:
        r = sess().get(
            _SINA_SPOT_URL,
            params={**_SINA_SPOT_PARAMS, "page": page},
            timeout=timeout,
        )
        r.raise_for_status()
        r.encoding = "utf-8"
        data = r.json()
        return data if isinstance(data, list) else []

    rows: list[dict[str, Any]] = []
    with ThreadPoolExecutor(max_workers=max(1, workers)) as pool:
        for page_rows in pool.map(fetch, range(1, page_count + 1)):
            rows.extend(page_rows)
    if not rows:
        raise RuntimeError("新浪快照为空")
    return _sina_spot_to_frame(rows)


def _fetch_spot() -> Any:
    """获取全市场实时快照：优先并发直连新浪，失败时回退 akshare 原实现。"""
    import akshare as ak

    last_exc: Exception | None = None
    for attempt in range(2):
        try:
            df = _fetch_spot_sina_fast()
            if df is not None and not df.empty:
                return df
        except Exception as exc:  # pragma: no cover
            last_exc = exc
            if attempt == 0:
                time.sleep(0.6)
    for attempt in range(2):
        try:
            df = _ak_spot(ak)
            if df is not None and not df.empty:
                return df
        except Exception as exc:  # pragma: no cover
            last_exc = exc
            time.sleep(2)
    if last_exc:
        raise last_exc
    return None


def _update_names_from_spot(df: Any, db_path_names: Path) -> int:
    """从快照更新本地股票名称缓存（代码,名称）。"""
    try:
        if df is None or df.empty or "代码" not in df.columns or "名称" not in df.columns:
            return 0
        rows = []
        for rec in df[["代码", "名称"]].to_dict("records"):
            raw = str(rec.get("代码", "")).strip()
            code = "".join(ch for ch in raw if ch.isdigit())[-6:]
            name = str(rec.get("名称", "")).strip()
            if len(code) == 6 and name:
                rows.append({"code": code, "name": name})
        if len(rows) < 100:
            return 0
        rows.sort(key=lambda r: r["code"])
        tmp = db_path_names.with_suffix(".csv.tmp")
        with open(tmp, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=["code", "name"])
            w.writeheader()
            w.writerows(rows)
        tmp.replace(db_path_names)
        return len(rows)
    except Exception:
        return 0


def _snapshot_is_stale(db: str | Path, target: str, df: Any) -> bool:
    """节假日快照会停留在上一交易日：抽查成交量是否与库内上一日完全相同。"""
    prev_day = None
    with _connect(db) as conn:
        row = conn.execute(
            "SELECT MAX(date) FROM stock_daily WHERE date < ?", (target,)
        ).fetchone()
        prev_day = row[0] if row else None
        if not prev_day:
            return False
        prev_vols = dict(
            conn.execute(
                "SELECT symbol, volume FROM stock_daily WHERE date=? ORDER BY symbol LIMIT 200",
                (prev_day,),
            ).fetchall()
        )
    if not prev_vols or df is None or df.empty or "代码" not in df.columns or "成交量" not in df.columns:
        return False
    same = compared = 0
    for rec in df[["代码", "成交量"]].to_dict("records"):
        sym = "".join(ch for ch in str(rec.get("代码", "")) if ch.isdigit())[-6:]
        if sym not in prev_vols:
            continue
        try:
            vol = float(rec.get("成交量"))
            pv = float(prev_vols[sym])
        except (TypeError, ValueError):
            continue
        if vol > 0 and pv > 0:
            compared += 1
            if abs(vol - pv) / pv < 0.005:
                same += 1
    return compared >= 20 and same / compared >= 0.5


def _build_spot_rows(db: str | Path, target: str, df: Any) -> tuple[list[list], int]:
    prev = _prev_close_map(db, target)
    if not prev:
        return [], 0

    def col(*names: str) -> str:
        for n in names:
            if n in df.columns:
                return n
        raise KeyError(f"快照缺少字段：{names}")

    c_code = col("代码", "symbol")
    c_prev = col("昨收", "昨收盘")
    c_open, c_high, c_low = col("今开", "开盘"), col("最高"), col("最低")
    c_last = col("最新价", "现价")
    c_vol, c_amt = col("成交量"), col("成交额")

    rows: list[list] = []
    bad = 0
    for rec in df.to_dict("records"):
        sym_raw = str(rec.get(c_code, "")).strip()
        sym = "".join(ch for ch in sym_raw if ch.isdigit())[-6:]
        if sym not in prev:
            continue
        try:
            pclose = prev[sym]
            raw_prev = float(rec.get(c_prev))
            last = float(rec.get(c_last))
            o, h, l = float(rec.get(c_open)), float(rec.get(c_high)), float(rec.get(c_low))
            vol, amt = float(rec.get(c_vol)), float(rec.get(c_amt))
            if raw_prev <= 0 or last <= 0 or vol <= 0 or amt <= 0:
                bad += 1
                continue
            # 校验未复权的真实涨跌幅（不是复权因子）
            if not (0.6 <= last / raw_prev <= 1.8):
                bad += 1
                continue
            ratio = pclose / raw_prev
            o, h, l, cl = o * ratio, h * ratio, l * ratio, last * ratio
            if not (0 < l <= min(o, cl) and h >= max(o, cl)):
                bad += 1
                continue
            rows.append([sym, target, o, h, l, cl, vol, amt])
        except Exception:
            bad += 1
            continue
    return rows, bad


# ── 分钟线兜底（快照/历史都缺的个股，如 CDR）──

def _minute_fill(db: str | Path, target: str, emit: Emit, limit: int = 40) -> int:
    import akshare as ak
    import pandas as pd

    prev_day = None
    with _connect(db) as conn:
        row = conn.execute(
            "SELECT MAX(date) FROM stock_daily WHERE date < ?", (target,)
        ).fetchone()
        prev_day = row[0] if row else None
    if not prev_day:
        return 0
    with _connect(db) as conn:
        prev_syms = {r[0] for r in conn.execute("SELECT symbol FROM stock_daily WHERE date=?", (prev_day,))}
        now_syms = {r[0] for r in conn.execute("SELECT symbol FROM stock_daily WHERE date=?", (target,))}
    missing = sorted(prev_syms - now_syms)
    if not missing:
        return 0
    last_map = _last_close_map(db, target)
    filled = 0
    for sym in missing[:limit]:
        if sym not in last_map:
            continue
        base_date, base_close = last_map[sym]
        try:
            m = _ak_minute(ak, symbol=_sina_prefix(sym), period="1", adjust="")
            if m is None or m.empty:
                continue
            m = m.copy()
            m["day"] = pd.to_datetime(m["day"])
            for c in ["open", "high", "low", "close", "volume", "amount"]:
                m[c] = pd.to_numeric(m[c], errors="coerce")
            m["d"] = m["day"].dt.strftime("%Y-%m-%d")
            agg = m.groupby("d").agg(
                open=("open", "first"),
                high=("high", "max"),
                low=("low", "min"),
                close=("close", "last"),
                volume=("volume", "sum"),
                amount=("amount", "sum"),
                bars=("close", "size"),
            )
            if target not in agg.index or base_date not in agg.index:
                continue
            r = agg.loc[target]
            b = agg.loc[base_date]
            if float(r["bars"]) < 10 or float(r["volume"]) <= 0 or float(r["amount"]) <= 0:
                continue
            if float(b["close"]) <= 0:
                continue
            ratio = base_close / float(b["close"])
            if not (0.02 <= ratio <= 20):
                continue
            if not (0.7 <= float(r["close"]) / float(b["close"]) <= 1.4):
                continue
            o, h, l, cl = (float(r[k]) * ratio for k in ("open", "high", "low", "close"))
            if not (0 < l <= min(o, cl) and h >= max(o, cl)):
                continue
            _write_rows(
                db,
                [[sym, target, o, h, l, cl, float(r["volume"]), float(r["amount"])]],
            )
            filled += 1
            emit(f"分钟线补齐 {sym}：收 {cl:.2f}，涨跌 {(cl / base_close - 1) * 100:+.2f}%", "info")
        except Exception as exc:
            emit(f"分钟线补齐 {sym} 失败：{type(exc).__name__}", "warn")
            continue
    return filled


# ── 校验 ──

def validate_day(db: str | Path, target: str) -> dict[str, Any]:
    with _connect(db) as conn:
        row = conn.execute(
            "SELECT COUNT(*) AS rows, COUNT(DISTINCT symbol) AS syms, "
            "SUM(CASE WHEN close IS NULL OR close<=0 OR volume<=0 OR turnover<=0 THEN 1 ELSE 0 END) AS bad_vals, "
            "SUM(CASE WHEN low>open OR low>close OR high<open OR high<close OR low<=0 THEN 1 ELSE 0 END) AS bad_ohlc "
            "FROM stock_daily WHERE date=?",
            (target,),
        ).fetchone()
        dup = conn.execute(
            "SELECT COUNT(*) FROM (SELECT symbol FROM stock_daily WHERE date=? GROUP BY symbol HAVING COUNT(*)>1)",
            (target,),
        ).fetchone()[0]
    rows = int(row[0] or 0)
    prev_count = _prev_day_count(db, target)
    coverage = rows / prev_count if prev_count else 0.0
    return {
        "date": target,
        "rows": rows,
        "syms": int(row[1] or 0),
        "bad_vals": int(row[2] or 0),
        "bad_ohlc": int(row[3] or 0),
        "dup": int(dup or 0),
        "prev_count": prev_count,
        "coverage": round(coverage, 4),
    }


# ── 单日补齐 ──

def _fill_one_date(
    db: str | Path,
    target: str,
    allow_spot: bool,
    emit: Emit,
    progress: Progress,
) -> dict[str, Any]:
    emit(f"检查 {target} 是否为交易日...", "info")
    if not _is_trading_day(target):
        emit(f"{target} 非交易日（无行情），跳过", "info")
        return {"date": target, "status": "holiday", "written": 0, "source": None}

    prev_count = _prev_day_count(db, target)
    emit(f"{target} 为交易日，前一数据日共 {prev_count} 只", "info")

    # 1) 收盘快照（仅最近已收盘交易日、且时间窗口可信）
    if allow_spot:
        try:
            emit("拉取新浪全市场收盘快照...", "info")
            spot = _fetch_spot()
            if _snapshot_is_stale(db, target, spot):
                emit(f"{target} 快照与上一交易日成交量一致，判断为非交易日，跳过", "info")
                return {"date": target, "status": "holiday", "written": 0, "source": None}
            names_n = _update_names_from_spot(spot, paths.names_path())
            if names_n:
                emit(f"股票名称缓存已更新（{names_n} 只）", "info")
            rows, bad = _build_spot_rows(db, target, spot)
            if prev_count and len(rows) >= prev_count * 0.95:
                _write_rows(db, rows)
                emit(f"快照写入 {len(rows)} 只（跳过/异常 {bad}）", "info")
                mfill = _minute_fill(db, target, emit)
                v = validate_day(db, target)
                emit(
                    f"快照校验：{v['rows']}/{prev_count}（覆盖率 {v['coverage'] * 100:.1f}%），"
                    f"非法OHLC {v['bad_ohlc']}，分钟线补 {mfill}",
                    "info",
                )
                if v["coverage"] >= 0.95 and v["bad_ohlc"] == 0 and v["bad_vals"] == 0:
                    return {"date": target, "status": "ok", "written": v["rows"], "source": "spot"}
                _delete_date_rows(db, target)
                emit("快照校验未通过，已清理本次写入，改用新浪历史日线补齐", "warn")
            else:
                emit(
                    f"快照仅得到 {len(rows)} 只（低于上一日 95%），不写入，改用新浪历史日线",
                    "warn",
                )
        except Exception as exc:
            emit(f"快照获取失败（{type(exc).__name__}），改用新浪历史日线", "warn")

    # 2) 新浪历史日线
    emit("开始新浪历史日线补数（预计 10~15 分钟）...", "info")
    ok, _bad = _history_fill(db, target, emit, lambda p, s: progress(10 + int(p * 0.8), s))
    mfill = _minute_fill(db, target, emit)
    v = validate_day(db, target)
    status = "ok" if (v["coverage"] >= 0.95 and v["bad_ohlc"] == 0 and v["bad_vals"] == 0) else "partial"
    emit(
        f"历史日线校验：{v['rows']}/{prev_count}（覆盖率 {v['coverage'] * 100:.1f}%），"
        f"缺失 {int(prev_count - v['rows'])} 只（多为停牌），分钟线补 {mfill}，非法OHLC {v['bad_ohlc']}",
        "info" if status == "ok" else "warn",
    )
    return {"date": target, "status": status, "written": v["rows"], "source": "history"}


# ── 总入口 ──

def run_update(
    db_path: str | Path | None = None,
    emit: Emit | None = None,
    progress: Progress | None = None,
    now: datetime | None = None,
) -> dict[str, Any]:
    """执行一次数据更新。返回摘要字典。"""
    emit = _emit_fn(emit)
    progress = _progress_fn(progress)
    db = str(db_path or paths.db_path())
    now = now or datetime.now()

    if not Path(db).exists():
        raise FileNotFoundError(f"数据库不存在：{db}")

    progress(2, "检查最新数据日期")
    before = _db_max_date(db)
    target = latest_completed_target(now).strftime("%Y-%m-%d")
    emit(f"当前数据库最新日期：{before}；目标日期：{target}（当前时间 {now:%Y-%m-%d %H:%M}）", "info")

    if before and before >= target:
        v0 = validate_day(db, target)
        if v0["coverage"] >= 0.95 and v0["bad_ohlc"] == 0 and v0["bad_vals"] == 0:
            emit(f"数据已是最新（{before}），无需更新", "info")
            progress(100, "已是最新")
            return {
                "status": "up_to_date",
                "data_date_before": before,
                "data_date_after": before,
                "added": [],
            }
        # 上次更新中断/数据源返回残缺时，库里可能只有极少量目标日行；清理后重新补齐
        removed = _delete_date_rows(db, target)
        before = _db_max_date(db)
        emit(
            f"检测到 {target} 数据不完整（{v0['rows']}/{v0['prev_count']} 只），"
            f"已清理残缺行 {removed} 条，重新补齐（当前最新完整日 {before}）",
            "warn",
        )
        if not before:
            raise RuntimeError("清理残缺目标日后数据库为空，请先回填历史数据")

    if now.weekday() < 5 and dtime(15, 0) <= now.time() < CLOSE_READY_TIME:
        emit(
            f"今日 15:00 已收盘，但数据需 15:02 后才开放更新；当前仍以 {target} 为目标。"
            f"请稍候再试。",
            "warn",
        )

    added: list[dict[str, Any]] = []
    progress(6, "尝试 Baostock 主源")
    ok_bs, code, msg = probe_baostock()
    if ok_bs:
        if not _baostock_ready(target):
            emit(
                f"Baostock 登录成功，但 {target} 数据尚未发布（通常 17:30 后更新），切换新浪备用源",
                "warn",
            )
            ok_bs = False
            code = ""
    if ok_bs:
        emit("Baostock 登录成功且当日数据已发布，尝试主源同步...", "info")
        try:
            from sequoia_x.core.config import Settings
            from sequoia_x.data.engine import DataEngine

            settings = Settings(
                db_path=db,
                start_date="2024-01-01",
                feishu_webhook_url="http://localhost/unused",
            )
            engine = DataEngine(settings)
            count = engine.sync_today_bulk(target_date=target)
            emit(f"Baostock 同步写入 {count} 条", "info")
            if count > 0:
                after_bs = _db_max_date(db)
                if after_bs and after_bs >= target:
                    v = validate_day(db, target)
                    if v["coverage"] >= 0.95 and v["bad_ohlc"] == 0 and v["bad_vals"] == 0:
                        emit(f"Baostock 主源补数成功，{target} 共 {v['rows']} 只", "info")
                        progress(100, "更新完成")
                        return {
                            "status": "ok",
                            "data_date_before": before,
                            "data_date_after": after_bs,
                            "added": [
                                {
                                    "date": target,
                                    "status": "ok",
                                    "written": v["rows"],
                                    "source": "baostock",
                                }
                            ],
                        }
                    removed = _delete_date_rows(db, target)
                    emit(
                        f"Baostock 仅返回 {v['rows']}/{v['prev_count']} 只（覆盖率 {v['coverage'] * 100:.1f}%），"
                        f"已清理本次写入 {removed} 条，切换新浪备用源",
                        "warn",
                    )
        except Exception as exc:
            _delete_date_rows(db, target)
            emit(f"Baostock 同步异常：{type(exc).__name__}：{exc}，已清理本次写入并切换新浪备用源", "warn")
    elif not ok_bs and code:
        emit(f"Baostock 不可用（{code} {msg}），切换新浪备用源", "warn")

    # 新浪流水线：按交易日顺序补齐
    before = _db_max_date(db)
    cur = date.fromisoformat(before)
    tgt = date.fromisoformat(target)
    missing_days: list[str] = []
    d = cur + timedelta(days=1)
    while d <= tgt:
        if d.weekday() < 5:
            missing_days.append(d.strftime("%Y-%m-%d"))
        d += timedelta(days=1)

    if not missing_days:
        progress(100, "已是最新")
        return {
            "status": "up_to_date",
            "data_date_before": before,
            "data_date_after": before,
            "added": [],
        }

    emit(f"待检查/补齐的日期：{', '.join(missing_days)}", "info")
    allow_spot = _spot_allowed(now)
    total_days = len(missing_days)
    for idx, day in enumerate(missing_days):
        base_pct = 10 + int(85 * idx / total_days)
        span = max(1, int(85 / total_days))

        def sub_progress(p: int, stage: str, _base=base_pct, _span=span) -> None:
            progress(min(97, _base + int(_span * p / 100)), stage)

        emit(f"—— 处理 {day}（{idx + 1}/{total_days}）——", "info")
        if idx == total_days - 1 and day != target:
            allow_spot = False
        try:
            res = _fill_one_date(db, day, allow_spot and day == target, emit, sub_progress)
        except Exception as exc:
            emit(f"处理 {day} 失败：{type(exc).__name__}：{exc}", "error")
            res = {"date": day, "status": "error", "written": 0, "source": None, "error": str(exc)}
        added.append(res)
        progress(min(97, base_pct + span), f"{day} 处理完成")

    after = _db_max_date(db)
    final_ok = bool(after and after >= target)
    if final_ok:
        emit(f"数据更新完成：最新数据日 {after}", "info")
        progress(100, "更新完成")
        status = "ok"
    else:
        emit(f"数据更新未完全成功：最新数据日仍为 {after}（目标 {target}）", "warn")
        progress(100, "部分完成")
        status = "partial"
    return {
        "status": status,
        "data_date_before": before,
        "data_date_after": after,
        "added": added,
    }
