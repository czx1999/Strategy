"""桌面入口：启动本地服务并用原生窗口（macOS WKWebView / Windows WebView2）打开界面。"""

from __future__ import annotations

import os
import sys
import time

from sequoia_x.app import paths


def main() -> None:
    # 首次启动会复制种子数据库，打印到终端便于排查
    paths.ensure_data_ready(log=lambda m: print(m, flush=True))

    from sequoia_x.app.server import start_server

    port = int(os.environ.get("SEQUOIA_APP_PORT", "0") or 0)
    try:
        httpd, actual_port = start_server("127.0.0.1", port)
    except OSError:
        httpd, actual_port = start_server("127.0.0.1", 0)
    url = f"http://127.0.0.1:{actual_port}/"

    # 无窗口模式（调试 / 自动化测试用）
    if os.environ.get("SEQUOIA_HEADLESS") == "1":
        print(f"SEQUOIA_URL={url}", flush=True)
        try:
            while True:
                time.sleep(3600)
        except KeyboardInterrupt:
            httpd.shutdown()
            return

    import webview

    webview.create_window(
        "Sequoia-X 选股",
        url,
        width=1380,
        height=900,
        min_size=(1120, 720),
        background_color="#0F1319",
        text_select=True,
        confirm_close=False,
    )
    try:
        webview.start()
    finally:
        httpd.shutdown()


if __name__ == "__main__":
    main()
