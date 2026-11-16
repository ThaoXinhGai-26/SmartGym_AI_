@echo off
setlocal
cd /d "%~dp0"
set "PYTHON=python"
where py >nul 2>nul
if not errorlevel 1 set "PYTHON=py -3"

if not exist ".venv\Scripts\python.exe" (
  %PYTHON% -m venv .venv
  if errorlevel 1 (
    echo Khong tao duoc moi truong Python. Hay cai Python 3.10+ va thu lai.
    pause
    exit /b 1
  )
)

".venv\Scripts\python.exe" -m pip install -r "server\requirements.txt"
if errorlevel 1 (
  echo Cai dat Flask that bai. Kiem tra ket noi Internet hoac Python pip.
  pause
  exit /b 1
)

pushd "server"
if errorlevel 1 (
  echo Khong tim thay thu muc server.
  pause
  exit /b 1
)

"..\.venv\Scripts\python.exe" -m starter.app
set "APP_EXIT_CODE=%ERRORLEVEL%"
popd
if not "%APP_EXIT_CODE%"=="0" (
  echo GymMaster dung do loi. Xem thong bao loi phia tren.
  pause
  exit /b %APP_EXIT_CODE%
)
