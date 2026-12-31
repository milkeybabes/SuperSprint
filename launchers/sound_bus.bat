@echo off
cd /d "%~dp0.."
python play.py --sound-bus %*
if errorlevel 1 pause
