@REM @nova: Compatibility launcher; canonical source is nova_body/nova/acting/computer/PLUCK_CHECK.cmd.
@echo off
call "%~dp0..\nova\acting\computer\PLUCK_CHECK.cmd" %*
exit /b %errorlevel%
