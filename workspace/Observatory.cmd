@echo off
REM @nova: Open the local Observatory control desk without starting Nova.
setlocal
pushd "%~dp0general_tools\faces\observatory" || exit /b 1
python -B build.py
if errorlevel 1 (
    echo Observatory could not be built. The original guide is still available under Orient\Architecture.
    pause
    popd
    exit /b 1
)
python -B desktop.py
if errorlevel 1 pause
popd
endlocal
