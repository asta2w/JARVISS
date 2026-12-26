@echo off
setlocal
cd /d "%~dp0"
set "PYTHONUTF8=1"
if exist "%LocalAppData%\Programs\Python\Python314\pythonw.exe" (
    start "" "%LocalAppData%\Programs\Python\Python314\pythonw.exe" -m jarvis --gui
) else (
    python -m jarvis --gui
    if errorlevel 1 pause
)
