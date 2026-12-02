@echo off
py -3 "%~dp0pinread.py" %*
exit /b %errorlevel%
