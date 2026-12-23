@echo off
REM @nova: Open the Observatory mobile preview from any relocated Nova Body on Windows.
setlocal
pushd "%~dp0..\.." || exit /b 1
python -B -m nova.gateway
if errorlevel 1 pause
popd
endlocal
