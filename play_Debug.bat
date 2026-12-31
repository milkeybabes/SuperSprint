@echo off
cd /d "%~dp0"
python play.py --debug %*
if errorlevel 1 pause
