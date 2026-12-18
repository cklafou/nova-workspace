@REM @nova: Compatibility launcher for general_tools/launch/witness/fetch_witness_model.cmd.
@echo off
call "%~dp0..\..\general_tools\launch\witness\fetch_witness_model.cmd" %*
exit /b %errorlevel%
