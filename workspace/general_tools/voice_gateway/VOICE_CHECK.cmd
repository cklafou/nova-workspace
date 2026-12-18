@REM @nova: Compatibility launcher for general_tools/faces/voice_gateway/VOICE_CHECK.cmd.
@echo off
call "%~dp0..\faces\voice_gateway\VOICE_CHECK.cmd" %*
exit /b %errorlevel%
