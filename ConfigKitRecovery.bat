@echo off
setlocal
title ConfigKit Recovery VIP Launcher
cd /d "%~dp0"
echo.
echo  ==========================================
echo       CONFIGKIT RECOVERY - VIP EDITION
echo  ==========================================
echo.
echo  Friendly tip: Keep important backups on a
echo  separate, healthy storage device.
echo.
where py >nul 2>nul
if %errorlevel%==0 (
  py -3 --version >nul 2>nul
  if %errorlevel%==0 (
    py -3 "%~dp0status_manager.py"
    goto :finished
  )
)
where python >nul 2>nul
if %errorlevel%==0 (
  python --version
  python "%~dp0status_manager.py"
  goto :finished
)
echo Python 3 is not installed or could not be found.
echo Install Python 3.10 or newer, then run this launcher again.
echo.
echo ConfigKit Recovery website:
echo https://huynhw19.github.io
echo GitHub project:
echo https://github.com/huynhw19/Configkit-recovery-
echo.
start "" "https://www.python.org/downloads/windows/"
pause
exit /b 1
:finished
if errorlevel 1 (
  echo.
  echo ConfigKit Recovery closed with an error.
  echo Check that Python 3.10+ and Tkinter are available.
  pause
)
endlocal
