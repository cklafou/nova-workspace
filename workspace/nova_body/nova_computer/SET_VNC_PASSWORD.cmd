@REM @nova: Compatibility launcher; canonical source is nova_body/nova/acting/computer/SET_VNC_PASSWORD.cmd.
@echo off
call "%~dp0..\nova\acting\computer\SET_VNC_PASSWORD.cmd" %*
exit /b %errorlevel%
