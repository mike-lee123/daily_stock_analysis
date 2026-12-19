@echo off
setlocal EnableExtensions DisableDelayedExpansion
chcp 65001 >nul
pushd "%~dp0" || (pause & exit /b 1)
title Taiwan Daily Stock v1.1
set "PYTHONUTF8=1"
set "PYTHONNOUSERSITE=1"
set "PYTHONPATH="
set "PYTHONHOME="
set "VIRTUAL_ENV="
set "LOG=.venv-tw-setup.log"
set "PY=.venv-tw\Scripts\python.exe"
set "UV=uv.exe"
echo Taiwan v1.1 %date% %time% >"%LOG%" || goto fail
echo [1/4] Checking project files and tools
for %%F in (taiwan.py tw_check.py main.py requirements.txt) do if not exist "%%F" goto missing
uv.exe --version >>"%LOG%" 2>&1 && goto ready
set "UV=.tw-tools\bin\uv.exe"
if exist "%UV%" goto ready
echo Installing uv...
py -3 -m pip install --target .tw-tools --only-binary=:all: uv >>"%LOG%" 2>&1
if exist "%UV%" goto ready
python -m pip install --target .tw-tools --only-binary=:all: uv >>"%LOG%" 2>&1
if exist "%UV%" goto ready
winget install --id astral-sh.uv -e --source winget --scope user >>"%LOG%" 2>&1
set "UV=%LOCALAPPDATA%\Microsoft\WinGet\Links\uv.exe"
if not exist "%UV%" goto fail
:ready
echo [2/4] Preparing isolated Python 3.12
if exist "%PY%" goto validate
"%UV%" venv --no-project --python 3.12 .venv-tw >>"%LOG%" 2>&1 || goto fail
:validate
"%PY%" -c "import sys;print(sys.version);sys.exit(sys.version_info[:2]!=(3,12) or sys.prefix==sys.base_prefix)" >>"%LOG%" 2>&1 || goto fail
"%PY%" taiwan.py >>"%LOG%" 2>&1 || goto fail
echo [3/4] Installing yfinance and checking Taiwan quotes
"%UV%" pip install --python "%PY%" yfinance >>"%LOG%" 2>&1 || goto fail
set "QUOTES=0"
"%PY%" -u tw_check.py >>"%LOG%" 2>&1 || set "QUOTES=1"
echo [4/4] Installing full project dependencies (may take several minutes)
"%UV%" pip install --python "%PY%" -r requirements.txt >>"%LOG%" 2>&1 || goto fail
"%UV%" pip check --python "%PY%" >>"%LOG%" 2>&1 || goto fail
if "%QUOTES%"=="1" goto partial
echo Installation and quotes verified.
set "RC=0"
goto done
:partial
echo Installed, but quote verification incomplete. Retry later.
set "RC=2"
goto done
:missing
echo Extract the complete tw-stock ZIP first.
:fail
echo Setup failed. Check write permissions and network access to GitHub and PyPI.
set "RC=1"
:done
echo Log: %LOG%
if exist "%LOG%" powershell.exe -NoProfile -Command "Get-Content -LiteralPath '.venv-tw-setup.log' -Encoding UTF8 -Tail 12; Select-String -Path '.venv-tw-setup.log' -Pattern '^TW:' -Encoding UTF8 | ForEach-Object { $_.Line }"
popd
pause
exit /b %RC%
