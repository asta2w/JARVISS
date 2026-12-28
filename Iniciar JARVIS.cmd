@echo off
setlocal
cd /d "%~dp0"
set "PYTHONUTF8=1"
if exist "%LocalAppData%\Programs\Python\Python314\pythonw.exe" (
    start "" "%LocalAppData%\Programs\Python\Python314\pythonw.exe" -m jarvis --chat
) else (
    python -m jarvis --chat
    if errorlevel 1 pause
)
