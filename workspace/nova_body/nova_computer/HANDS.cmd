@REM @nova: Compatibility launcher; canonical source is nova_body/nova/acting/computer/HANDS.cmd.
@echo off
call "%~dp0..\nova\acting\computer\HANDS.cmd" %*
exit /b %errorlevel%
