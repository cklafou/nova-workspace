@REM @nova: Compatibility launcher; canonical source is nova_body/nova/acting/computer/TUNE_UP.cmd.
@echo off
call "%~dp0..\nova\acting\computer\TUNE_UP.cmd" %*
exit /b %errorlevel%
