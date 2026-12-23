#!/bin/bash
# 构建 macOS 应用（.app）与安装镜像（.dmg）
# 用法：bash packaging/build_mac.sh
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

PY="${PYTHON:-$ROOT/.venv/bin/python}"
VERSION="1.1.1"
ARCH="$(uname -m)"

if [ ! -x "$PY" ]; then
  if command -v "$PY" >/dev/null 2>&1; then
    PY="$(command -v "$PY")"
  else
    echo "未找到 Python 环境：$PY"
    echo "请先执行：uv sync --extra dev --extra desktop"
    exit 1
  fi
fi
PY="$(cd "$(dirname "$PY")" && pwd)/$(basename "$PY")"

echo "[1/4] 生成应用图标..."
"$PY" packaging/make_icon.py

echo "[2/4] PyInstaller 打包（约 40~60 秒）..."
rm -rf build/sequoia dist/Sequoia-X dist/Sequoia-X.app
"$PY" -m PyInstaller --noconfirm --clean packaging/sequoia.spec

echo "[3/4] 整理 .app 并 ad-hoc 签名..."
# BUNDLE 已把全部依赖收进 .app；删除并排的 COLLECT 中间目录，避免重复占用空间
rm -rf dist/Sequoia-X
codesign --force --deep --sign - dist/Sequoia-X.app >/dev/null 2>&1 || true

echo "[4/4] 生成 DMG..."
STAGE="$(mktemp -d)"
cp -R dist/Sequoia-X.app "$STAGE/"
ln -s /Applications "$STAGE/Applications"
DMG="dist/Sequoia-X_${VERSION}_${ARCH}.dmg"
rm -f "$DMG"
hdiutil create -volname "Sequoia-X" -srcfolder "$STAGE" -ov -format UDZO "$DMG" >/dev/null
rm -rf "$STAGE"

echo "完成："
echo "  App: $ROOT/dist/Sequoia-X.app"
echo "  DMG: $ROOT/$DMG"
