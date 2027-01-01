@echo off
setlocal
pushd "%~dp0app" || exit /b 1
if not exist "runtime\python.exe" (
  echo Please extract the entire ZIP before starting.
  pause
  exit /b 1
)
echo Chess Lab - keep this window open while playing.
echo If the browser does not open, copy the address below into it.
"runtime\python.exe" -B -X utf8 play.py
popd
pause
