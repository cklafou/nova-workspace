@REM @nova: Compatibility launcher for general_tools/launch/witness/start_witness.cmd.
@echo off
call "%~dp0..\..\general_tools\launch\witness\start_witness.cmd" %*
exit /b %errorlevel%
