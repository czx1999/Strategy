@echo off
rem Build Sequoia-X for Windows (onedir exe + optional Inno Setup installer)
rem Usage: double-click this file, or run: packaging\build_windows.bat
setlocal enabledelayedexpansion
chcp 65001 >nul
cd /d "%~dp0\.."

set "PY=python"
where %PY% >nul 2>nul
if errorlevel 1 (
  echo [ERROR] Python 3.10+ not found in PATH. Install Python from https://www.python.org/downloads/
  pause
  exit /b 1
)

echo [1/5] Installing build dependencies...
%PY% -m pip install --upgrade pip
%PY% -m pip install -r packaging\requirements_desktop.txt
%PY% -m pip install akshare baostock pydantic-settings python-dotenv rich pandas requests

echo [2/5] Generating icon...
%PY% packaging\make_icon.py

echo [3/5] Running PyInstaller...
if exist build\sequoia rmdir /s /q build\sequoia
if exist dist\Sequoia-X rmdir /s /q dist\Sequoia-X
%PY% -m PyInstaller --noconfirm --clean packaging\sequoia.spec
if errorlevel 1 (
  echo [ERROR] PyInstaller build failed.
  pause
  exit /b 1
)

if not exist "dist\Sequoia-X\Sequoia-X.exe" (
  echo [ERROR] dist\Sequoia-X\Sequoia-X.exe not found.
  pause
  exit /b 1
)
echo     Output folder: dist\Sequoia-X

echo [4/5] Building installer with Inno Setup (optional)...
set "ISCC="
where iscc >nul 2>nul && set "ISCC=iscc"
if not defined ISCC if exist "%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe" set "ISCC=%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe"
if not defined ISCC if exist "%ProgramFiles%\Inno Setup 6\ISCC.exe" set "ISCC=%ProgramFiles%\Inno Setup 6\ISCC.exe"
if defined ISCC (
  "%ISCC%" packaging\sequoia_setup.iss
  if errorlevel 1 (
    echo [WARN] Inno Setup failed. You can still use dist\Sequoia-X\Sequoia-X.exe directly.
  ) else (
    echo     Installer: dist\Sequoia-X_Setup_1.0.0.exe
  )
) else (
  echo [SKIP] Inno Setup 6 not found. Install it from https://jrsoftware.org/isinfo.php and re-run,
  echo        or distribute the whole dist\Sequoia-X folder directly.
)

echo [5/5] Done.
pause
