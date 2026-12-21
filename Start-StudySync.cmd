@echo off
setlocal
cd /d "%~dp0"
if not exist ".desktop-env\Scripts\python.exe" (
  echo Setting up StudySync-Engine for the first time. Python 3.12 is recommended.
  where py.exe >nul 2>nul
  if errorlevel 1 (
    python -m venv .desktop-env
  ) else (
    py -3 -m venv .desktop-env
  )
)
if not exist ".desktop-env\Scripts\python.exe" goto problem
fc /b requirements-desktop.txt ".desktop-env\installed.txt" >nul 2>nul
if errorlevel 1 (
  ".desktop-env\Scripts\python.exe" -m pip install -r requirements-desktop.txt
  if errorlevel 1 goto problem
  copy /y requirements-desktop.txt ".desktop-env\installed.txt" >nul
)
".desktop-env\Scripts\python.exe" src\desktop.py %*
if not errorlevel 1 exit /b 0
:problem
echo The desktop could not open. Check Python 3.12, your connection and the message above.
pause
exit /b 1
