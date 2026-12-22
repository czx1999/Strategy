# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller 打包配置（macOS .app / Windows 免安装目录）。

构建命令（在项目根目录执行）：
    macOS:   .venv/bin/pyinstaller --noconfirm --clean packaging/sequoia.spec
    Windows: pyinstaller --noconfirm --clean packaging\\sequoia.spec
"""

import os
import sys
from pathlib import Path

from PyInstaller.utils.hooks import collect_data_files

ROOT = Path(SPECPATH).resolve().parent  # noqa: F821
IS_MAC = sys.platform == "darwin"
IS_WIN = sys.platform.startswith("win")

# ---- 只读资源：前端静态页 + 种子数据（首次启动复制到用户数据目录） ----
datas = [
    (str(ROOT / "sequoia_x" / "app" / "web"), "web"),
    (str(ROOT / "data" / "sequoia_v2.db"), "seed"),
    (str(ROOT / "data" / "stock_names.csv"), "seed"),
]
seed_cache = ROOT / "data" / "analytics_cache.json"
if seed_cache.exists():
    datas.append((str(seed_cache), "seed"))
# akshare 可能读取包内数据文件
datas += collect_data_files("akshare")
datas += collect_data_files("baostock")

# ---- 隐式导入：pywebview 平台后端按运行时动态加载 ----
hiddenimports = [
    "webview",
    "webview.platforms",
]
if IS_MAC:
    hiddenimports += [
        "webview.platforms.cocoa",
        "objc",
        "AppKit",
        "Foundation",
        "WebKit",
        "Quartz",
        "Cocoa",
    ]
if IS_WIN:
    hiddenimports += [
        "webview.platforms.winforms",
        "webview.platforms.edgechromium",
        "clr",
        "pythonnet",
        "tkinter",
    ]

excludes = [
    "matplotlib",
    "IPython",
    "jupyter",
    "notebook",
    "pytest",
    "hypothesis",
    "PyQt5",
    "PyQt6",
    "PySide2",
    "PySide6",
    "wx",
    "sphinx",
]

a = Analysis(  # noqa: F821
    [str(ROOT / "run_app.py")],
    pathex=[str(ROOT)],
    binaries=[],
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=excludes,
    noarchive=False,
    optimize=0,
)

pyz = PYZ(a.pure)  # noqa: F821

icon_file = ROOT / "packaging" / ("icon.icns" if IS_MAC else "icon.ico")

if IS_MAC:
    exe = EXE(  # noqa: F821
        pyz,
        a.scripts,
        [],
        exclude_binaries=True,
        name="Sequoia-X",
        debug=False,
        bootloader_ignore_signals=False,
        strip=False,
        upx=False,
        console=False,
        disable_windowed_traceback=False,
        argv_emulation=False,
        target_arch=None,
        codesign_identity=None,
        entitlements_file=None,
        icon=str(icon_file),
    )
    coll = COLLECT(  # noqa: F821
        exe,
        a.binaries,
        a.datas,
        strip=False,
        upx=False,
        upx_exclude=[],
        name="Sequoia-X",
    )
    app = BUNDLE(  # noqa: F821
        coll,
        name="Sequoia-X.app",
        icon=str(icon_file),
        bundle_identifier="com.sequoiax.desktop",
        version="1.0.0",
        info_plist={
            "CFBundleDisplayName": "Sequoia-X 选股",
            "CFBundleName": "Sequoia-X",
            "CFBundleShortVersionString": "1.0.0",
            "CFBundleVersion": "1.0.0",
            "NSHighResolutionCapable": True,
            "NSAppTransportSecurity": {"NSAllowsLocalNetworking": True},
            "LSMinimumSystemVersion": "11.0",
            "LSApplicationCategoryType": "public.app-category.finance",
            "NSHumanReadableCopyright": "Sequoia-X 策略选股终端",
        },
    )
else:
    exe = EXE(  # noqa: F821
        pyz,
        a.scripts,
        [],
        exclude_binaries=True,
        name="Sequoia-X",
        debug=False,
        bootloader_ignore_signals=False,
        strip=False,
        upx=False,
        console=False,
        disable_windowed_traceback=False,
        icon=str(icon_file) if IS_WIN else None,
    )
    coll = COLLECT(  # noqa: F821
        exe,
        a.binaries,
        a.datas,
        strip=False,
        upx=False,
        upx_exclude=[],
        name="Sequoia-X",
    )
