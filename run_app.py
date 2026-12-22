"""Sequoia-X 桌面版入口脚本。

打包入口与开发直跑入口：
    .venv/bin/python run_app.py
"""

import multiprocessing
import os
import sys


def _selftest() -> int:
    """打包自检：确认核心依赖与数据源库在冻结环境中可正常导入。"""
    errors = []
    for name in ("numpy", "pandas", "requests", "akshare", "baostock", "webview"):
        try:
            mod = __import__(name)
            print(f"[ok] {name} {getattr(mod, '__version__', '')}".rstrip(), flush=True)
        except Exception as exc:  # noqa: BLE001
            errors.append(f"{name}: {type(exc).__name__}: {exc}")
            print(f"[fail] {name}: {type(exc).__name__}: {exc}", flush=True)
    try:
        import akshare as ak

        for fn in ("stock_zh_a_daily", "stock_zh_a_spot", "stock_zh_a_minute", "tool_trade_date_hist_sina"):
            if not hasattr(ak, fn):
                errors.append(f"akshare.{fn} missing")
        import baostock as bs

        if not hasattr(bs, "login"):
            errors.append("baostock.login missing")
    except Exception as exc:  # noqa: BLE001
        errors.append(f"api: {type(exc).__name__}: {exc}")
    if errors:
        print("SELFTEST_FAIL", errors, flush=True)
        return 1
    print("SELFTEST_OK", flush=True)
    return 0


def _main() -> None:
    if os.environ.get("SEQUOIA_SELFTEST") == "1":
        sys.exit(_selftest())
    if getattr(sys, "frozen", False):
        # 打包后工作目录可能是用户主目录，确保相对路径以可执行文件目录为基准
        base = os.path.dirname(sys.executable)
        os.chdir(base)
    from sequoia_x.app.desktop import main

    main()


if __name__ == "__main__":
    multiprocessing.freeze_support()
    _main()
