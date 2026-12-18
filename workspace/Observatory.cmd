@echo off
REM @nova: Build and open the local Observatory atlas without starting any Nova services.
setlocal
pushd "%~dp0general_tools\faces\observatory" || exit /b 1
python -B build.py
if errorlevel 1 (
    echo Observatory could not be built. The original guide is still available under Orient\Architecture.
    pause
    popd
    exit /b 1
)
start "" "%CD%\Temp\Observatory.html"
popd
endlocal
