@REM @nova: Compatibility launcher; canonical source is nova_body/nova/acting/computer/RUN_SETUP.cmd.
@echo off
call "%~dp0..\nova\acting\computer\RUN_SETUP.cmd" %*
exit /b %errorlevel%
