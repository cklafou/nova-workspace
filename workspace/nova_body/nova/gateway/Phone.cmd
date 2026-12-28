@rem @nova: Open the private phone connection panel using the installed Python and per-user transport.
@echo off
setlocal
pushd "%~dp0..\.." || exit /b 1
python -B -m nova.gateway.setup_phone
if errorlevel 1 (
  echo Close any existing Observatory Phone window and check the error above.
  pause
)
popd
