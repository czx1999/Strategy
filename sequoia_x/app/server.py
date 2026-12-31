"""本地 HTTP 服务：为桌面/浏览器界面提供 API 与静态资源。

仅监听 127.0.0.1。长任务（数据更新、选股、推送、统计刷新）在后台线程执行，
前端通过轮询 /api/tasks/current 获取进度与日志。
"""

from __future__ import annotations

import json
import os
import re
import threading
import time
import traceback
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlparse

from sequoia_x.app import (
    analytics,
    bs_monitor,
    custom,
    focus,
    intraday,
    lhb,
    paths,
    runner,
    state,
    stock_detail,
    updater,
    version_check,
)

APP_VERSION = "1.8.0"

MIME = {
    ".html": "text/html; charset=utf-8",
    ".js": "application/javascript; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".svg": "image/svg+xml",
    ".png": "image/png",
    ".ico": "image/x-icon",
    ".json": "application/json; charset=utf-8",
    ".woff2": "font/woff2",
}


class TaskManager:
    """同一时间只允许一个后台任务。"""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._task: dict[str, Any] | None = None
        self._seq = 0

    def current(self) -> dict[str, Any]:
        with self._lock:
            if not self._task:
                return {"status": "idle"}
            snapshot = dict(self._task)
            snapshot["logs"] = list(self._task["logs"])
            return snapshot

    def is_running(self) -> bool:
        with self._lock:
            return bool(self._task and self._task.get("status") == "running")

    def start(self, kind: str, title: str, target) -> dict[str, Any]:
        with self._lock:
            if self._task and self._task.get("status") == "running":
                return {"error": "busy", "message": "已有任务正在运行，请等待完成"}
            self._seq += 1
            self._task = {
                "id": self._seq,
                "kind": kind,
                "title": title,
                "status": "running",
                "progress": 0,
                "stage": "准备中",
                "logs": [],
                "result": None,
                "error": None,
                "started_at": datetime.now().strftime("%H:%M:%S"),
                "finished_at": None,
            }
            task_id = self._seq

        def emit(msg: str, level: str = "info") -> None:
            with self._lock:
                if self._task and self._task["id"] == task_id:
                    logs = self._task["logs"]
                    logs.append({"t": datetime.now().strftime("%H:%M:%S"), "level": level, "msg": str(msg)})
                    if len(logs) > 1500:
                        del logs[: len(logs) - 1500]

        def progress(pct: int, stage: str) -> None:
            with self._lock:
                if self._task and self._task["id"] == task_id:
                    self._task["progress"] = max(0, min(100, int(pct)))
                    self._task["stage"] = stage

        def run() -> None:
            try:
                result = target(emit, progress)
                with self._lock:
                    if self._task and self._task["id"] == task_id:
                        self._task["status"] = "done"
                        self._task["progress"] = 100
                        self._task["stage"] = "完成"
                        self._task["result"] = result
            except Exception as exc:  # noqa: BLE001
                emit(f"任务异常：{type(exc).__name__}: {exc}", "error")
                with self._lock:
                    if self._task and self._task["id"] == task_id:
                        self._task["status"] = "error"
                        self._task["error"] = f"{type(exc).__name__}: {exc}"
                        self._task["stage"] = "失败"
            finally:
                with self._lock:
                    if self._task and self._task["id"] == task_id:
                        self._task["finished_at"] = datetime.now().strftime("%H:%M:%S")
                try:
                    (paths.data_dir() / "last_task.log").write_text(
                        "\n".join(
                            f"[{x['t']}] {x['level'].upper():5s} {x['msg']}" for x in self.current().get("logs", [])
                        ),
                        encoding="utf-8",
                    )
                except Exception:
                    pass

        threading.Thread(target=run, daemon=True, name=f"task-{kind}").start()
        return {"ok": True, "id": task_id}


tasks = TaskManager()


# ── 任务定义 ──

def _task_update(emit, progress):
    res = updater.run_update(emit=emit, progress=progress)
    emit(
        f"更新结果：{res.get('status')}，最新数据日 {res.get('data_date_after')}",
        "info",
    )
    return res


def _task_select(push: bool):
    def _run(emit, progress):
        return runner.run_selection(emit=emit, progress=progress, push=push)

    return _run


def _task_intraday():
    def _run(emit, progress):
        return intraday.run_intraday(emit=emit, progress=progress)

    return _run


def _task_pipeline(push: bool):
    def _run(emit, progress):
        def up_progress(p: int, stage: str) -> None:
            progress(int(p * 0.55), f"数据更新：{stage}")

        res_up = updater.run_update(emit=emit, progress=up_progress)
        emit(f"数据更新阶段结束：最新数据日 {res_up.get('data_date_after')}", "info")

        def sel_progress(p: int, stage: str) -> None:
            progress(55 + int(p * 0.45), f"选股：{stage}")

        detail = runner.run_selection(emit=emit, progress=sel_progress, push=push)
        return {"update": res_up, "selection": detail}

    return _run


def _task_push_run(run_id: int):
    def _run(emit, progress):
        progress(20, "推送飞书")
        cards = runner.push_run(run_id, emit)
        progress(100, "推送完成")
        return {"run_id": run_id, "cards": cards}

    return _run


def _task_analytics_refresh():
    def _run(emit, progress):
        progress(5, "计算策略统计")
        res = analytics.get_analytics(force=True, emit=emit)
        progress(100, "统计完成")
        return {"data_date": res.get("data_date"), "elapsed_sec": res.get("elapsed_sec")}

    return _run


def is_allowed_external_url(url: str) -> bool:
    """只允许在系统浏览器打开雪球个股页与本项目的 GitHub Release 页面。"""
    try:
        parsed = urlparse(str(url or "").strip())
    except ValueError:
        return False
    if parsed.scheme != "https":
        return False
    host = (parsed.hostname or "").lower()
    if host in ("xueqiu.com", "www.xueqiu.com"):
        return True
    if host == "github.com":
        prefix = f"/{version_check.REPO}/releases"
        if parsed.path == prefix or parsed.path.startswith(prefix + "/"):
            return True
    return False


# ── HTTP Handler ──

class Handler(BaseHTTPRequestHandler):
    server_version = f"SequoiaX/{APP_VERSION}"

    def log_message(self, fmt: str, *args: Any) -> None:  # 静默常规访问日志
        return

    # helpers
    def _json(self, obj: Any, code: int = 200) -> None:
        body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _read_body(self) -> dict[str, Any]:
        try:
            length = int(self.headers.get("Content-Length", "0") or 0)
        except ValueError:
            length = 0
        if length <= 0:
            return {}
        raw = self.rfile.read(min(length, 1_000_000))
        try:
            data = json.loads(raw.decode("utf-8"))
            return data if isinstance(data, dict) else {}
        except Exception:
            return {}

    def _serve_static(self, rel_path: str) -> None:
        base = paths.web_dir().resolve()
        target = (base / rel_path).resolve()
        if not str(target).startswith(str(base)) or not target.is_file():
            self._json({"error": "not_found"}, 404)
            return
        data = target.read_bytes()
        ctype = MIME.get(target.suffix.lower(), "application/octet-stream")
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        self.wfile.write(data)

    # GET
    def do_GET(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        path = parsed.path
        query = parse_qs(parsed.query)
        try:
            if path == "/" or path == "/index.html":
                return self._serve_static("index.html")
            if path == "/favicon.ico":
                ico = paths.web_dir() / "favicon.ico"
                if ico.exists():
                    return self._serve_static("favicon.ico")
                self.send_response(204)
                self.end_headers()
                return
            if path.startswith("/static/"):
                return self._serve_static(path[len("/static/"):])
            if path == "/api/health":
                return self._json({"ok": True, "version": APP_VERSION})
            if path == "/api/update_check":
                force = (query.get("force") or ["0"])[0].lower() in ("1", "true", "yes")
                return self._json(version_check.check_update(APP_VERSION, force=force))
            if path == "/api/overview":
                return self._json(runner.overview())
            if path == "/api/strategies":
                return self._json({"strategies": runner.strategies_meta()})
            if path == "/api/custom_strategies":
                return self._json(
                    {
                        "strategies": custom.list_strategies(),
                        "catalog": custom.catalog(),
                        "catalog_version": custom.CATALOG_VERSION,
                    }
                )
            if path == "/api/tasks/current":
                return self._json(tasks.current())
            if path == "/api/runs":
                limit = 100
                if "limit" in query:
                    try:
                        limit = max(1, min(500, int(query["limit"][0])))
                    except ValueError:
                        pass
                return self._json({"runs": state.list_runs(limit)})
            if path.startswith("/api/runs/"):
                run_id = int(path.rsplit("/", 1)[-1])
                return self._json(runner.build_run_detail(run_id))
            if path == "/api/analytics":
                return self._json(analytics.get_analytics())
            if path == "/api/intraday":
                return self._json({"session": intraday.session_status(), "last": intraday.get_last()})
            if path == "/api/bs_monitor":
                return self._json(bs_monitor.status())
            if path == "/api/focus":
                return self._json(focus.boot())
            if path == "/api/stock/kline":
                q = (query.get("q") or query.get("symbol") or [""])[0].strip()
                period = (query.get("period") or ["m5"])[0]
                algo = (query.get("algo") or ["tdx"])[0]
                try:
                    return self._json(stock_detail.get_kline_detail(q, period=period, algo=algo))
                except stock_detail.StockLookupError as exc:
                    return self._json({"error": str(exc), "suggestions": exc.suggestions}, 404)
                except Exception as exc:  # noqa: BLE001
                    return self._json({"error": str(exc)}, 502)
            if path == "/api/stock/detail":
                q = (query.get("q") or query.get("symbol") or [""])[0].strip()
                try:
                    return self._json(stock_detail.get_stock_detail(q))
                except stock_detail.StockLookupError as exc:
                    return self._json({"error": str(exc), "suggestions": exc.suggestions}, 404)
                except Exception as exc:  # noqa: BLE001
                    return self._json({"error": str(exc)}, 502)
            if path == "/api/lhb":
                date = (query.get("date") or [""])[0].strip() or None
                refresh = (query.get("refresh") or ["0"])[0].lower() in ("1", "true", "yes")
                try:
                    return self._json(lhb.get_day(date, refresh=refresh))
                except ValueError as exc:
                    return self._json({"error": str(exc)}, 400)
            if path == "/api/lhb/stock":
                code = (query.get("code") or [""])[0].strip()
                try:
                    days = max(5, min(180, int((query.get("days") or ["60"])[0])))
                except ValueError:
                    days = 60
                try:
                    return self._json(lhb.lookup_stock(code, days))
                except ValueError as exc:
                    return self._json({"error": str(exc)}, 400)
            if path == "/api/settings":
                cfg = state.load_config()
                return self._json(
                    {
                        "webhook_configured": bool(cfg.get("webhook")),
                        "auto_push": bool(cfg.get("auto_push", True)),
                        "data_dir": str(paths.data_dir()),
                        "app_version": APP_VERSION,
                        "latest_date": runner.latest_data_date(),
                    }
                )
            self._json({"error": "not_found"}, 404)
        except Exception as exc:  # noqa: BLE001
            self._json({"error": str(exc), "type": type(exc).__name__}, 500)

    # POST
    def do_POST(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        path = parsed.path
        body = self._read_body()
        try:
            if path == "/api/tasks/update":
                return self._json(tasks.start("update", "更新行情数据", _task_update))
            if path == "/api/tasks/select":
                push = bool(body.get("push"))
                return self._json(tasks.start("select", "执行选股" + ("并推送" if push else ""), _task_select(push)))
            if path == "/api/tasks/intraday":
                status = intraday.session_status()
                if not status["allowed"]:
                    return self._json({"error": status["message"]}, 400)
                auto = bool(body.get("auto"))
                return self._json(
                    tasks.start(
                        "intraday",
                        "盘中预选（自动刷新）" if auto else "盘中预选",
                        _task_intraday(),
                    )
                )
            if path == "/api/tasks/pipeline":
                push = bool(body.get("push"))
                return self._json(tasks.start("pipeline", "一键更新并选股", _task_pipeline(push)))
            if path == "/api/tasks/push_run":
                run_id = int(body.get("run_id") or 0)
                if run_id <= 0:
                    return self._json({"error": "invalid run_id"}, 400)
                return self._json(tasks.start("push", f"推送飞书（记录 #{run_id}）", _task_push_run(run_id)))
            if path == "/api/tasks/analytics_refresh":
                return self._json(tasks.start("analytics", "刷新策略统计", _task_analytics_refresh()))
            if path == "/api/bs_monitor/refresh":
                return self._json(bs_monitor.refresh())
            if path == "/api/focus/set":
                q = str(body.get("q") or body.get("symbol") or "").strip()
                try:
                    return self._json({"ok": True, "settings": focus.set_focus(q)})
                except stock_detail.StockLookupError as exc:
                    return self._json({"error": str(exc), "message": str(exc), "suggestions": exc.suggestions}, 400)
                except Exception as exc:  # noqa: BLE001
                    return self._json({"error": str(exc)}, 400)
            if path == "/api/focus/settings":
                try:
                    return self._json(
                        focus.update_settings(
                            sound=(bool(body["sound"]) if "sound" in body else None),
                            feishu=(bool(body["feishu"]) if "feishu" in body else None),
                            clear=bool(body.get("clear")),
                            remove=(str(body["remove"]).strip() if body.get("remove") else None),
                            select=(str(body["select"]).strip() if body.get("select") is not None else None),
                        )
                    )
                except Exception as exc:  # noqa: BLE001
                    return self._json({"error": str(exc)}, 400)
            if path == "/api/focus/refresh":
                return self._json(focus.refresh())
            if path == "/api/settings":
                cfg = state.load_config()
                changed = False
                if isinstance(body.get("webhook"), str) and body["webhook"].strip():
                    state.update_webhook(body["webhook"].strip())
                    changed = True
                if body.get("clear_webhook"):
                    cfg["webhook"] = ""
                    state.save_config(cfg)
                    changed = True
                if "auto_push" in body:
                    cfg = state.load_config()
                    cfg["auto_push"] = bool(body.get("auto_push"))
                    state.save_config(cfg)
                    changed = True
                if changed:
                    runner.invalidate_overview()
                return self._json({"ok": True, "changed": changed})
            if path == "/api/custom_strategies/save":
                draft = body.get("strategy") if isinstance(body.get("strategy"), dict) else body
                try:
                    item = custom.save_strategy(draft)
                except ValueError as exc:
                    return self._json({"error": str(exc)}, 400)
                return self._json({"ok": True, "strategy": item, "strategies": custom.list_strategies()})
            if path == "/api/custom_strategies/delete":
                sid = str(body.get("id") or "").strip()
                if not sid or not custom.delete_strategy(sid):
                    return self._json({"error": "策略不存在或已删除"}, 400)
                return self._json({"ok": True, "strategies": custom.list_strategies()})
            if path == "/api/custom_strategies/toggle":
                sid = str(body.get("id") or "").strip()
                item = custom.get_strategy(sid)
                if not item:
                    return self._json({"error": "策略不存在"}, 400)
                item["enabled"] = bool(body.get("enabled"))
                try:
                    item = custom.save_strategy(item)
                except ValueError as exc:
                    return self._json({"error": str(exc)}, 400)
                return self._json({"ok": True, "strategy": item, "strategies": custom.list_strategies()})
            if path == "/api/custom_strategies/restore_builtins":
                res = custom.restore_builtins()
                return self._json({"ok": True, "restored": res["restored"], "strategies": res["strategies"]})
            if path == "/api/custom_strategies/import":
                raw = body.get("data") if "data" in body else body.get("text", "")
                try:
                    res = custom.import_strategies(raw)
                except ValueError as exc:
                    return self._json({"error": str(exc)}, 400)
                return self._json(
                    {
                        "ok": True,
                        "added": res["added"],
                        "errors": res["errors"],
                        "strategies": custom.list_strategies(),
                    }
                )
            if path == "/api/custom_strategies/export":
                sid = str(body.get("id") or "").strip()
                try:
                    payload = custom.export_payload(sid)
                except ValueError as exc:
                    return self._json({"error": str(exc)}, 400)
                exp_dir = paths.data_dir() / "exports"
                exp_dir.mkdir(parents=True, exist_ok=True)
                stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                if sid:
                    safe = re.sub(r'[\\/:*?"<>|\s]+', "_", payload["strategies"][0]["name"])[:24] or "策略"
                    filename = f"策略_{safe}_{stamp}.json"
                else:
                    filename = f"策略_全部_{stamp}.json"
                target = exp_dir / filename
                target.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
                return self._json(
                    {
                        "ok": True,
                        "path": str(target),
                        "count": len(payload["strategies"]),
                        "data": payload,
                    }
                )
            if path == "/api/custom_strategies/test":
                if tasks.is_running():
                    return self._json({"error": "busy", "message": "已有任务正在运行，请稍后再试跑"}, 409)
                draft = body.get("strategy") if isinstance(body.get("strategy"), dict) else body
                try:
                    res = custom.evaluate_draft(draft)
                except ValueError as exc:
                    return self._json({"error": str(exc)}, 400)
                names = runner.load_names()
                symbols = res.pop("symbols", [])
                res["matches"] = [{"symbol": s, "name": names.get(s, "")} for s in symbols[:200]]
                return self._json(res)
            if path == "/api/export_csv":
                run_id = int(body.get("run_id") or 0)
                detail = runner.build_run_detail(run_id)
                import csv

                exp_dir = paths.data_dir() / "exports"
                exp_dir.mkdir(parents=True, exist_ok=True)
                filename = f"选股结果_{detail['data_date']}_#{run_id}.csv"
                target = exp_dir / filename
                short_map = {s["key"]: s["short_reason"] for s in detail["strategies"]}
                with open(target, "w", newline="", encoding="utf-8-sig") as f:
                    w = csv.writer(f)
                    w.writerow(["代码", "名称", "命中策略", "入选原因", "雪球链接"])
                    for s in detail["stocks"]:
                        reasons = "；".join(f"{runner.label_of(k)}: {short_map.get(k, '')}" for k in s["strategies"])
                        w.writerow([s["symbol"], s["name"], " + ".join(s["strategy_labels"]), reasons, s["xueqiu"]])
                return self._json({"ok": True, "path": str(target), "rows": len(detail["stocks"])})
            if path == "/api/open_url":
                url = str(body.get("url") or "").strip()
                if not is_allowed_external_url(url):
                    return self._json({"error": "不支持打开该链接"}, 400)
                import webbrowser

                threading.Thread(target=lambda: webbrowser.open(url), daemon=True).start()
                return self._json({"ok": True})
            if path == "/api/settings/test_push":
                cfg = state.load_config()
                webhook = cfg.get("webhook", "")
                if not webhook:
                    return self._json({"ok": False, "message": "尚未配置 Webhook"})
                ok, msg = _send_test_message(webhook)
                return self._json({"ok": ok, "message": msg})
            self._json({"error": "not_found"}, 404)
        except Exception as exc:  # noqa: BLE001
            self._json({"error": str(exc), "type": type(exc).__name__}, 500)


def _send_test_message(webhook: str) -> tuple[bool, str]:
    try:
        import requests

        payload = {
            "msg_type": "interactive",
            "card": {
                "header": {"title": {"tag": "plain_text", "content": "Sequoia-X 选股"}, "template": "blue"},
                "elements": [
                    {
                        "tag": "div",
                        "text": {
                            "tag": "lark_md",
                            "content": f"**测试消息**：飞书推送配置成功。\n**时间**：{datetime.now():%Y-%m-%d %H:%M:%S}",
                        },
                    }
                ],
            },
        }
        resp = requests.post(
            webhook,
            data=json.dumps(payload),
            headers={"Content-Type": "application/json"},
            timeout=10,
        )
        data = resp.json()
        if resp.status_code == 200 and data.get("code") == 0:
            return True, "测试消息已发送，请查看飞书群"
        return False, f"发送失败：HTTP {resp.status_code}"
    except Exception as exc:  # noqa: BLE001
        return False, f"发送异常：{type(exc).__name__}"


class _Server(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True


def start_server(host: str = "127.0.0.1", port: int = 0) -> tuple[_Server, int]:
    paths.ensure_data_ready()
    httpd = _Server((host, port), Handler)
    actual_port = httpd.server_address[1]
    thread = threading.Thread(target=httpd.serve_forever, name="http-server", daemon=True)
    thread.start()
    return httpd, actual_port


if __name__ == "__main__":  # 开发模式：python -m sequoia_x.app.server
    port = int(os.environ.get("SEQUOIA_APP_PORT", "8765"))
    srv, p = start_server("127.0.0.1", port)
    print(f"Sequoia-X 本地服务已启动：http://127.0.0.1:{p}/", flush=True)
    try:
        while True:
            time.sleep(3600)
    except KeyboardInterrupt:
        srv.shutdown()
