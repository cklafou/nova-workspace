@REM @nova: Compatibility launcher; canonical source is nova_body/nova/acting/computer/TOOLKIT.cmd.
@echo off
call "%~dp0..\nova\acting\computer\TOOLKIT.cmd" %*
exit /b %errorlevel%
