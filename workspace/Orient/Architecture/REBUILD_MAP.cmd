@REM @nova: Open or rebuild the architecture map using its canonical tool location.
@echo off
setlocal
python "%~dp0..\..\general_tools\maps\architecture_map\build.py"
endlocal
