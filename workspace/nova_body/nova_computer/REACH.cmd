@REM @nova: Compatibility launcher; canonical source is nova_body/nova/acting/computer/REACH.cmd.
@echo off
call "%~dp0..\nova\acting\computer\REACH.cmd" %*
exit /b %errorlevel%
