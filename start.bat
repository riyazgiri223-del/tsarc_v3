@echo off
rem Double-click to run tsarc on your own computer.
cd /d "%~dp0"
where python >nul 2>nul
if %errorlevel%==0 (
  python serve.py
) else (
  where py >nul 2>nul
  if %errorlevel%==0 (
    py serve.py
  ) else (
    echo Python 3 is required. Install it from https://www.python.org/downloads/ and try again.
    pause
  )
)
