@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo.
echo  SQL Lab    http://127.0.0.1:8765/
echo  关闭这个窗口就会停止网站
echo.
start "" http://127.0.0.1:8765/
where python >nul 2>nul && (
  python -m http.server 8765
) || (
  py -m http.server 8765
)
pause
