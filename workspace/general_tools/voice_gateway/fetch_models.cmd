@REM @nova: Compatibility launcher for general_tools/faces/voice_gateway/fetch_models.cmd.
@echo off
call "%~dp0..\faces\voice_gateway\fetch_models.cmd" %*
exit /b %errorlevel%
