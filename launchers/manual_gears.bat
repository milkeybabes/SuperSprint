@echo off
cd /d "%~dp0.."
python play.py --gears %*
if errorlevel 1 pause
