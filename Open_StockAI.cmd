@echo off
setlocal
chcp 65001 >nul
pushd "%~dp0" || (pause & exit /b 1)
title StockAI Taiwan v1.2 - Keep this window open
set "PYTHONUTF8=1"
set "PY=.venv-tw\Scripts\python.exe"
if not exist "%PY%" goto missing
if not exist "stockai_tw.html" goto missing
if not exist "api\app.py" goto missing
"%PY%" -c "from opencc import OpenCC;OpenCC('s2twp')" >nul 2>&1 && goto ready
set "TOOL=uv.exe"
if exist ".tw-tools\bin\uv.exe" set "TOOL=.tw-tools\bin\uv.exe"
"%TOOL%" pip install --python "%PY%" opencc-python-reimplemented==0.1.7 || goto fail
:ready
echo Starting http://127.0.0.1:8000/tw - keep this window open.
"%PY%" -u stockai_tw.py
if errorlevel 1 goto fail
popd
exit /b 0
:missing
echo Copy all three v1.2 files into the existing project. Run Start_TW.cmd for a new install.
goto stop
:fail
echo Check the error above. If port 8000 is occupied, stop the old server with Ctrl+C.
:stop
popd
pause
exit /b 1
