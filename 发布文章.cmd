@echo off
chcp 65001 >nul
pushd "%~dp0"
where py >nul 2>nul
if %errorlevel%==0 (
  py -3 "tools\publish.py" %*
) else (
  python "tools\publish.py" %*
)
echo.
pause
popd
