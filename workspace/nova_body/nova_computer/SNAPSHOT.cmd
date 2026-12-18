@REM @nova: Compatibility launcher; canonical source is nova_body/nova/acting/computer/SNAPSHOT.cmd.
@echo off
call "%~dp0..\nova\acting\computer\SNAPSHOT.cmd" %*
exit /b %errorlevel%
